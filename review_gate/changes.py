"""Read from git what a repository would publish: each changed file and the hash of its content."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def git(directory: Path, *args: str, index: Path | None = None) -> str:
    environ = {**os.environ, "GIT_INDEX_FILE": str(index)} if index else None
    return subprocess.run(
        ["git", "-C", str(directory), *args],
        env=environ,
        check=True,
        capture_output=True,
        text=True,
        errors="surrogateescape",
    ).stdout


def repository(directory: Path) -> Path | None:
    try:
        return Path(git(directory, "rev-parse", "--show-toplevel").strip())
    except subprocess.CalledProcessError:
        return None


def base_commit(repo: Path) -> str:
    """Where the branch left the remote's default branch, or the empty tree without one."""
    for ref in ("origin/HEAD", "origin/main", "origin/master"):
        try:
            return git(repo, "merge-base", "HEAD", ref).strip()
        except subprocess.CalledProcessError:
            continue
    return git(repo, "hash-object", "-t", "tree", os.devnull).strip()


# A changed file: its path, and its mode and content hash, all zeros once deleted.
Change = tuple[str, str]


def diff(repo: Path, *args: str, index: Path | None = None) -> set[Change]:
    raw = git(repo, "diff", "--raw", "--no-renames", "--no-abbrev", "-z", *args, index=index)
    fields = raw.split("\0")[:-1]
    entries = zip((status.split() for status in fields[::2]), fields[1::2])
    return {(path, f"{status[1]} {status[3]}") for status, path in entries}


def paths(seen: set[Change]) -> set[str]:
    return {path for path, _ in seen}


def changes(repo: Path) -> set[Change]:
    """Changes since the base, both as committed and as they are in the working tree."""
    base = base_commit(repo)
    with tempfile.TemporaryDirectory() as directory:
        # Adding untracked files to a copy leaves the real index alone. copy2 keeps its
        # modification time, which git compares to notice an edit made in the same second.
        index = Path(directory) / "index"
        real_index = repo / git(repo, "rev-parse", "--git-path", "index").strip()
        if real_index.exists():
            shutil.copy2(real_index, index)
        git(repo, "add", "-A", index=index)
        working_tree = diff(repo, "--cached", base, index=index)
    try:
        committed = diff(repo, base, "HEAD")
    except subprocess.CalledProcessError:  # A repository with no commits yet.
        committed = set()
    return working_tree | committed
