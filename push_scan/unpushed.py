"""Read what a repository's remotes don't have yet."""

import subprocess
from collections.abc import Iterator
from pathlib import Path


def git(directory: Path, *arguments: str, stdin: bytes | None = None) -> bytes:
    command = ["git", "-C", str(directory), *arguments]
    return subprocess.run(command, input=stdin, capture_output=True, check=True).stdout


def is_repository(directory: Path) -> bool:
    command = ["git", "-C", str(directory), "rev-parse", "--is-inside-work-tree"]
    return subprocess.run(command, capture_output=True, check=False).returncode == 0


def unpushed(directory: Path) -> Iterator[tuple[str, bytes]]:
    """Each file and message in local commits that no remote has."""
    revisions = ("--exclude=refs/stash", "--all", "--not", "--remotes")
    listing = git(directory, "rev-list", "--objects", *revisions)
    header = "--batch=%(objectname) %(objecttype) %(objectsize) %(rest)"
    batch = git(directory, "cat-file", header, stdin=listing)
    offset = 0
    while offset < len(batch):
        start = batch.index(b"\n", offset) + 1
        sha, kind, size, path = batch[offset : start - 1].decode(errors="replace").split(" ", 3)
        content = batch[start : start + int(size)]
        offset = start + int(size) + 1
        if kind == "blob":
            yield path, content
        elif kind != "tree":
            # The message only: every commit carries its author's address.
            yield f"the message of {kind} {sha[:7]}", content.partition(b"\n\n")[2]
