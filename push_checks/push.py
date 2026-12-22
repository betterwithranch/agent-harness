from collections.abc import Iterable
from dataclasses import dataclass

from git_command import git
from git_names import name_bytes, read_name, shown_name
from git_output import ChangedFile, GitObject
from published_item import PublishedItem, short_name


@dataclass(frozen=True)
class Ref:
    local_sha: str
    remote_name: str

    @classmethod
    def from_hook_line(cls, line: str) -> "Ref":
        # The first field is the refspec as typed, which may hold spaces.
        # Only a space separates them: a ref name can hold other blank characters.
        _, local_sha, remote_name, _ = line.rstrip("\n").rsplit(" ", 3)
        return cls(local_sha, remote_name)

    @property
    def deletes(self) -> bool:
        return not self.local_sha.strip("0")


@dataclass(frozen=True)
class Push:
    url: str
    refs: tuple[Ref, ...]

    @classmethod
    def from_hook_input(cls, url: str, lines: Iterable[str]) -> "Push":
        refs = (Ref.from_hook_line(line) for line in lines if line.strip())
        return cls(url, tuple(ref for ref in refs if not ref.deletes))

    def published_items(self) -> list[PublishedItem]:
        if not self.refs:
            return []
        held = self._fetch_destination_tips()
        wanted = [ref.local_sha for ref in self.refs] + [f"^{sha}" for sha in held]
        # Read from stdin, because a repository can have more refs than a command line holds.
        revisions = _lines(wanted)
        listing = shown_name(git("rev-list", "--objects", "--stdin", stdin=revisions))
        # Not `splitlines`, which also splits on characters a file name can hold.
        entries = (line.partition(" ") for line in listing.split("\n")[:-1])
        paths = {sha: {path} if path else set() for sha, _, path in entries}
        changed = self._changed_files(git("rev-list", "--stdin", stdin=revisions))
        names = [PublishedItem.name_of(path) for path in sorted(self._new_names(changed))]
        for file in changed:
            if file.sha in paths:
                paths[file.sha].add(file.path)
        ref_names = [
            PublishedItem("a branch or tag name", name_bytes(ref.remote_name)) for ref in self.refs
        ]
        return ref_names + names + self._contents(paths)

    def _fetch_destination_tips(self) -> list[str]:
        # Tracking refs can be stale, or describe another repository, so the destination is asked.
        listing = git("ls-remote", "--refs", "--heads", "--tags", "--", self.url)
        lines = read_name(listing).split("\n")[:-1]
        tips = {ref: sha for sha, ref in (line.split("\t") for line in lines)}
        held = git("cat-file", "--batch-check", stdin=_lines(tips.values())).splitlines()
        missing = [ref for ref, line in zip(tips, held, strict=True) if line.endswith(b" missing")]
        if missing:
            # Without them, git could not tell which history the destination already has.
            options = ["--quiet", "--no-tags", "--no-write-fetch-head", "--stdin"]
            git("fetch", *options, self.url, stdin=_lines(missing))
        return list(tips.values())

    def _new_names(self, changed: list[ChangedFile]) -> set[str]:
        # A name the destination already has stays published, so editing that file adds nothing.
        names = {file.path for file in changed if file.added}
        peeled = _lines(f"{ref.local_sha}^{{}}" for ref in self.refs)
        for line in git("cat-file", "--batch-check", stdin=peeled).decode().splitlines():
            sha, kind, _ = line.split()
            if kind == "tree":
                # A tag can point straight at a tree, whose names no commit lists.
                listing = git("ls-tree", "-r", "-t", "--name-only", "-z", sha)
                names.update(map(shown_name, listing.split(b"\0")[:-1]))
        return names

    def _changed_files(self, commits: bytes) -> list[ChangedFile]:
        # Plumbing, so that no `log.*` setting of the user's changes what is listed.
        options = ["--stdin", "--root", "--no-commit-id", "-r", "-z", "--no-renames"]
        options += ["--diff-filter=d", "--cc", "--raw"]
        return ChangedFile.from_diff_tree(git("diff-tree", *options, stdin=commits))

    def _contents(self, paths: dict[str, set[str]]) -> list[PublishedItem]:
        items = []
        for found in GitObject.from_batch(git("cat-file", "--batch", stdin=_lines(paths))):
            if found.kind == "blob":
                items += [
                    PublishedItem(path, found.content) for path in sorted(paths[found.sha])
                ] or [PublishedItem(short_name(found.kind, found.sha), found.content)]
            elif found.kind != "tree":
                text = found.published_text
                items.append(PublishedItem.message_of(found.kind, found.sha, text))
        return items


def _lines(values: Iterable[str]) -> bytes:
    return name_bytes("".join(f"{value}\n" for value in values))
