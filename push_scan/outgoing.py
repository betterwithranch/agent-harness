"""List what a push would send that its remote doesn't have yet."""

import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from push_command import Push


@dataclass(frozen=True)
class OutgoingItem:
    """A ref name, a commit or tag message, or a file."""

    kind: str
    revision: str
    path: str
    content: bytes


def git(directory: Path, *arguments: str, stdin: bytes | None = None) -> bytes:
    return subprocess.run(
        ["git", "-C", str(directory), *arguments], input=stdin, capture_output=True, check=True
    ).stdout


def lookup(directory: Path, *arguments: str) -> str:
    """Like `git`, but empty when git has no answer."""
    result = subprocess.run(
        ["git", "-C", str(directory), *arguments], capture_output=True, check=False
    )
    return result.stdout.decode().strip() if result.returncode == 0 else ""


def remote_of(push: Push) -> str:
    branch = lookup(push.directory, "branch", "--show-current")
    keys = (f"branch.{branch}.pushRemote", "remote.pushDefault", f"branch.{branch}.remote")
    configured = (lookup(push.directory, "config", key) for key in keys)
    return push.remote or next(filter(None, configured), "origin")


def sources(push: Push) -> list[str]:
    """The revisions to send. Errs on the side of more when a refspec can't be resolved."""
    if {"-d", "--delete"} & set(push.options):
        return []
    chosen: list[str] = []
    if {"--all", "--branches", "--mirror"} & set(push.options):
        chosen.append("--branches")
    if {"--tags", "--mirror", "--follow-tags"} & set(push.options):
        chosen.append("--tags")
    for refspec in push.refspecs:
        source = refspec.removeprefix("+").split(":", 1)[0]
        if not source:
            continue  # `:branch` deletes.
        sha = lookup(push.directory, "rev-parse", "--verify", "--quiet", f"{source}^{{object}}")
        chosen.extend([sha] if sha else ["--branches", "--tags", "HEAD"])
    if not push.refspecs and not {"--all", "--branches", "--mirror"} & set(push.options):
        chosen.append("HEAD")
    return chosen


def ref_names(push: Push) -> list[str]:
    """The branch and tag names the remote would get."""
    names = [spec.removeprefix("+").split(":")[-1] for spec in push.refspecs]
    if {"--all", "--branches", "--mirror"} & set(push.options):
        heads = lookup(push.directory, "for-each-ref", "--format=%(refname:short)", "refs/heads")
        names += heads.split()
    if {"--tags", "--mirror", "--follow-tags"} & set(push.options):
        names += lookup(push.directory, "tag", "--list").split()
    if not push.refspecs or "HEAD" in names:
        names.append(lookup(push.directory, "branch", "--show-current"))
    return names


def changed_files(directory: Path, revisions: list[str]) -> Iterator[tuple[str, str, str]]:
    """The commit, blob and path of every file each commit added or changed."""
    options = ("--raw", "--no-abbrev", "--no-renames", "--root", "-m", "-z", "--format=%x01%h")
    output = git(directory, "log", *options, *revisions)
    fields = iter(output.decode(errors="replace").split("\0"))
    commit = ""
    for field in fields:
        field = field.lstrip("\n")
        if field.startswith("\x01"):
            commit = field[1:]
        elif field.startswith(":"):
            blob, status = field.split()[3:5]
            path = next(fields)
            if status != "D":
                yield commit, blob, path


def outgoing_objects(push: Push) -> Iterator[OutgoingItem]:
    """Every name, message and file new to the remote, including files later deleted."""
    revisions = sources(push)
    if not revisions:
        return
    for name in ref_names(push):
        yield OutgoingItem("ref", "", name, b"")
    remote = remote_of(push)
    if remote in lookup(push.directory, "remote").split():
        revisions += ["--not", f"--remotes={remote}"]
    listing = git(push.directory, "rev-list", "--objects", *revisions)
    lines = listing.decode(errors="replace").split("\n")
    listed = dict(line.partition(" ")[::2] for line in lines if line)
    files = list(changed_files(push.directory, revisions))
    requests = "".join(f"{sha}\n" for sha in listed).encode()
    batch = git(push.directory, "cat-file", "--batch", stdin=requests)
    contents = {}
    offset = 0
    while offset < len(batch):
        end = batch.index(b"\n", offset)
        sha, kind, size = batch[offset:end].decode().split()
        content = batch[end + 1 : end + 1 + int(size)]
        offset = end + 2 + int(size)
        if kind in ("commit", "tag"):
            # Scan the message only: author addresses are part of every commit.
            yield OutgoingItem(kind, sha, "", content.partition(b"\n\n")[2])
        elif kind == "blob":
            contents[sha] = content
    for commit, blob, path in files:
        # Content the remote already has is not rescanned, but its new name is.
        yield OutgoingItem("file", commit, path, contents.get(blob, b""))
    for sha in contents.keys() - {blob for _, blob, _ in files}:
        yield OutgoingItem("file", "", listed[sha], contents[sha])
