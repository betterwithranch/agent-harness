"""Find the session's repositories, and say which may run hooks and which have changed."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BRANCH_REFS = ("origin/HEAD", "origin/main", "origin/master")


class GitError(OSError):
    """Git failed for a reason the caller doesn't expect."""


def git(directory: Path, *arguments: str, absent_status: int | None = None) -> str | None:
    """The command's output, or None when it exits with `absent_status`."""
    result = subprocess.run(
        # Without optional locks, `status` can't make another process's git command fail.
        ["git", "--no-optional-locks", "-C", str(directory), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return result.stdout.strip()
    if result.returncode == absent_status:
        return None
    raise GitError(result.stderr.strip())


def is_checkout(directory: Path) -> bool:
    return (directory / ".git").exists()


@dataclass(frozen=True)
class Repo:
    path: Path

    def default_ref(self) -> str | None:
        for ref in DEFAULT_BRANCH_REFS:
            verify = ("rev-parse", "--verify", "--quiet", ref)
            if git(self.path, *verify, absent_status=1) is not None:
                return ref
        return None

    def settings(self, ref: str) -> dict[str, object]:
        """`.claude/settings.json` as committed at `ref`, not as in the working tree."""
        if not git(self.path, "ls-tree", ref, "--", ".claude/settings.json"):
            return {}
        text = git(self.path, "show", f"{ref}:.claude/settings.json")
        return json.loads(text) if text else {}

    def has_changes(self) -> bool:
        if git(self.path, "status", "--porcelain"):
            return True
        ref = self.default_ref()
        # With no default branch there's nothing to compare with: count it, so it's reported.
        return ref is None or git(self.path, "rev-list", "--count", f"{ref}..HEAD") != "0"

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
