import os
from collections.abc import Iterable
from dataclasses import dataclass

from git_command import git
from git_output import ChangedFile, GitObject, shown_name
from published_item import PublishedItem, short_name


@dataclass(frozen=True)
class Push:
    """What a push sends: deletions, which send nothing, are left out."""

    url: str
    local_shas: tuple[str, ...]
    remote_names: tuple[str, ...]

    @classmethod
    def from_hook_input(cls, url: str, lines: Iterable[str]) -> "Push":
        # The first field is the refspec as typed, which may hold spaces.
        # Only a space separates them: a ref name can hold other blank characters.
        fields = [line.rstrip("\n").rsplit(" ", 3) for line in lines if line.strip()]
        # A deletion is sent as an object ID of zeros.
        sent = [(sha, name) for _, sha, name, _ in fields if sha.strip("0")]
        return cls(url, tuple(sha for sha, _ in sent), tuple(name for _, name in sent))

    def published_items(self) -> list[PublishedItem]:
        if not self.local_shas:
            return []
        held = self._fetch_destination_tips()
        wanted = [*self.local_shas, *(f"^{sha}" for sha in held)]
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
            PublishedItem("a branch or tag name", os.fsencode(name)) for name in self.remote_names
        ]
        return ref_names + names + self._contents(paths)

    def _fetch_destination_tips(self) -> list[str]:
        # Tracking refs can be stale, or describe another repository, so the destination is asked.
        listing = git("ls-remote", "--refs", "--heads", "--tags", "--", self.url)
        lines = os.fsdecode(listing).split("\n")[:-1]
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
        peeled = _lines(f"{sha}^{{}}" for sha in self.local_shas)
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
    return os.fsencode("".join(f"{value}\n" for value in values))
