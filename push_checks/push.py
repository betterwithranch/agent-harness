from collections.abc import Iterable
from dataclasses import dataclass

from git_command import git
from git_output import ChangedFile, GitObject
from published_item import PublishedItem


@dataclass(frozen=True)
class _Ref:
    local_sha: str
    remote_name: str

    @classmethod
    def from_hook_line(cls, line: str) -> "_Ref":
        # The first field is the refspec as typed, which may hold spaces.
        _, local_sha, remote_name, _ = line.rsplit(maxsplit=3)
        return cls(local_sha, remote_name)

    @property
    def deletes(self) -> bool:
        return not self.local_sha.strip("0")


@dataclass(frozen=True)
class Push:
    url: str
    refs: tuple[_Ref, ...]

    @classmethod
    def from_hook_input(cls, url: str, lines: Iterable[str]) -> "Push":
        refs = (_Ref.from_hook_line(line) for line in lines if line.strip())
        return cls(url, tuple(ref for ref in refs if not ref.deletes))

    def published_items(self) -> list[PublishedItem]:
        if not self.refs:
            return []
        held = self._fetch_destination_tips()
        wanted = [ref.local_sha for ref in self.refs] + [f"^{sha}" for sha in held]
        # Read from stdin, because a repository can have more refs than a command line holds.
        revisions = _lines(wanted)
        history = ["--ignore-missing", "--stdin"]
        listing = git("rev-list", "--objects", *history, stdin=revisions).decode(errors="replace")
        # Not `splitlines`, which also splits on characters a file name can hold.
        entries = (line.partition(" ") for line in listing.split("\n")[:-1])
        paths = {sha: {path} if path else set() for sha, _, path in entries}
        changed = self._changed_files(git("rev-list", *history, stdin=revisions))
        names = [
            PublishedItem(f"the name of {path}", path.encode(), path)
            for path in sorted({file.path for file in changed})
        ]
        for file in changed:
            if file.sha in paths:
                paths[file.sha].add(file.path)
        ref_names = [
            PublishedItem("a branch or tag name", ref.remote_name.encode(errors="surrogateescape"))
            for ref in self.refs
        ]
        return ref_names + names + self._contents(paths)

    def _fetch_destination_tips(self) -> list[str]:
        # Tracking refs can be stale, or describe another repository, so the destination is asked.
        listing = git("ls-remote", "--refs", "--heads", "--tags", "--", self.url)
        lines = listing.decode(errors="surrogateescape").split("\n")[:-1]
        tips = {ref: sha for sha, ref in (line.split("\t") for line in lines)}
        held = git("cat-file", "--batch-check", stdin=_lines(tips.values())).splitlines()
        missing = [ref for ref, line in zip(tips, held, strict=True) if line.endswith(b" missing")]
        if missing:
            # Without them, git could not tell which history the destination already has.
            options = ["--quiet", "--no-tags", "--no-write-fetch-head", "--stdin"]
            git("fetch", *options, self.url, stdin=_lines(missing))
        return list(tips.values())

    def _changed_files(self, commits: bytes) -> list[ChangedFile]:
        # Plumbing, so that no `log.*` setting of the user's changes what is listed.
        options = ["--stdin", "--root", "--no-commit-id", "-r", "-z", "--no-renames"]
        options += ["--diff-filter=d", "--cc", "--raw"]
        return ChangedFile.from_diff_tree(git("diff-tree", *options, stdin=commits))

    def _contents(self, paths: dict[str, set[str]]) -> list[PublishedItem]:
        items = []
        for found in GitObject.from_batch(git("cat-file", "--batch", stdin=_lines(paths))):
            short = f"{found.kind} {found.sha[:7]}"
            if found.kind == "blob":
                items += [
                    PublishedItem(path, found.content, path) for path in sorted(paths[found.sha])
                ] or [PublishedItem(short, found.content)]
            elif found.kind != "tree":
                items.append(PublishedItem(f"the message of {short}", found.message))
        return items


def _lines(values: Iterable[str]) -> bytes:
    return "".join(f"{value}\n" for value in values).encode(errors="surrogateescape")
