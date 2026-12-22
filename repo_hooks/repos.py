"""Find the session's repositories, and say which may run hooks and which have changed."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

# Full names, checked exactly, so that a tag or branch of the same short name can't stand in.
DEFAULT_BRANCH_REFS = tuple(f"refs/remotes/origin/{name}" for name in ("HEAD", "main", "master"))
SETTINGS_PATH = ".claude/settings.json"


class GitError(OSError):
    """Git failed for a reason the caller doesn't expect."""


def git(directory: Path, *arguments: str) -> str:
    return _run_git(directory, arguments).stdout.strip()


def _run_git(
    directory: Path,
    arguments: tuple[str, ...],
    *,
    stdin: str | None = None,
    expected: tuple[int, ...] = (0,),
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        # Without optional locks, `status` can't make another process's git command fail.
        ["git", "--no-optional-locks", "-C", str(directory), *arguments],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode not in expected:
        raise GitError(result.stderr.strip())
    return result


def is_checkout(directory: Path) -> bool:
    return (directory / ".git").exists()


@dataclass(frozen=True)
class Repo:
    path: Path

    def git_dir(self) -> Path:
        """This checkout's own git directory, which is removed with it."""
        return Path(git(self.path, "rev-parse", "--absolute-git-dir"))

    def default_ref(self) -> str | None:
        for ref in DEFAULT_BRANCH_REFS:
            verify = ("show-ref", "--verify", "--quiet", ref)
            if _run_git(self.path, verify, expected=(0, 1)).returncode == 0:
                return ref
        return None

    def settings(self, ref: str | None) -> dict[str, object]:
        """The settings as committed at `ref`, or as checked out when there is no ref."""
        if ref is None:
            file = self.path / SETTINGS_PATH
            text = file.read_text() if file.exists() else ""
        else:
            text = self._committed(ref, SETTINGS_PATH)
        return json.loads(text) if text.strip() else {}

    def _committed(self, ref: str, path: str) -> str:
        """The file at `path` in `ref`, following symbolic links, or nothing if there is none."""
        arguments = ("cat-file", "--batch", "--follow-symlinks")
        answer = _run_git(self.path, arguments, stdin=f"{ref}:{path}\n").stdout
        header, _, content = answer.partition("\n")
        kind = header.split()
        if kind[0] == "symlink":
            raise GitError(f"`{path}` at {ref} links outside the repository")
        return content if kind[1:2] == ["blob"] else ""

    def has_changes(self, ref: str) -> bool:
        """Uncommitted changes, or commits that `ref` doesn't have.

        A linked worktree inside this checkout is a repository of its own, so it doesn't count.
        """
        nested = [
            f":(exclude,literal){tree.path.relative_to(self.path)}"
            for tree in self.worktrees()
            if self.path in tree.path.parents
        ]
        # Asked for, because `status.showUntrackedFiles=no` would hide new files.
        status = ("status", "--porcelain", "--untracked-files=normal", "--", ".", *nested)
        if git(self.path, *status):
            return True
        return git(self.path, "rev-list", "--count", f"{ref}..HEAD") != "0"

    def worktrees(self) -> list[Repo]:
        """This checkout and its linked worktrees.

        Only this checkout when git can't list them, so that what reads it next reports why.
        """
        try:
            listing = git(self.path, "worktree", "list", "--porcelain")
        except GitError:
            return [self]
        paths = [
            Path(line.removeprefix("worktree ")).resolve()
            for line in listing.splitlines()
            if line.startswith("worktree ")
        ]
        return [Repo(path) for path in paths if path.is_dir()]


@dataclass(frozen=True)
class Session:
    """The repositories under the directory the session started in."""

    root: Path
    root_loads_natively: bool

    def repos(self) -> list[Repo]:
        """The repositories whose hooks this plugin runs, worktrees included."""
        if is_checkout(self.root):
            checkouts = [self.root]
        else:
            checkouts = sorted(path for path in self.root.iterdir() if is_checkout(path))
        found: dict[Path, Repo] = {}
        for checkout in checkouts:
            for repo in Repo(checkout).worktrees():
                if not self._claude_code_runs(repo, edit=False):
                    found[repo.path] = repo
        return list(found.values())

    def repo_of(self, file_path: Path) -> Repo | None:
        """The repository whose hooks an edit to `file_path` should run."""
        if ".git" in file_path.parts:
            return None
        top = next((parent for parent in file_path.parents if is_checkout(parent)), None)
        repo = next((repo for repo in self.repos() if repo.path == top), None)
        if repo is None or self._claude_code_runs(repo, edit=True):
            return None
        return repo

    def _claude_code_runs(self, repo: Repo, *, edit: bool) -> bool:
        """Whether Claude Code runs the hooks itself: every hook of the start checkout, and
        the edit hooks of that checkout's worktrees.
        """
        if not (self.root_loads_natively and is_checkout(self.root)):
            return False
        return repo.path == self.root or (edit and repo in Repo(self.root).worktrees())
