"""Find the session's repositories, and say which may run hooks and which have changed."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BRANCH_REFS = ("origin/HEAD", "origin/main", "origin/master")


def git(directory: Path, *arguments: str) -> str | None:
    """The command's output, or None when git fails."""
    result = subprocess.run(
        ["git", "-C", str(directory), *arguments], capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else None


@dataclass(frozen=True)
class Repo:
    path: Path

    @property
    def name(self) -> str:
        return self.path.name

    def default_ref(self) -> str | None:
        for ref in DEFAULT_BRANCH_REFS:
            if git(self.path, "rev-parse", "--verify", "--quiet", ref) is not None:
                return ref
        return None

    def settings(self, ref: str) -> dict[str, object]:
        """`.claude/settings.json` as committed at `ref`, not as in the working tree."""
        text = git(self.path, "show", f"{ref}:.claude/settings.json")
        return json.loads(text) if text else {}

    def has_changes(self) -> bool:
        if git(self.path, "status", "--porcelain"):
            return True
        ref = self.default_ref()
        return bool(ref) and git(self.path, "rev-list", "--count", f"{ref}..HEAD") != "0"

    def worktrees(self) -> list[Repo]:
        """This checkout and its linked worktrees."""
        listing = git(self.path, "worktree", "list", "--porcelain") or ""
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
        if (self.root / ".git").exists():
            checkouts = [self.root]
        else:
            checkouts = sorted(path for path in self.root.iterdir() if (path / ".git").exists())
        found: dict[Path, Repo] = {}
        for checkout in checkouts:
            for repo in Repo(checkout).worktrees():
                if not (self.root_loads_natively and repo.path == self.root):
                    found[repo.path] = repo
        return list(found.values())

    def repo_of(self, file_path: Path) -> Repo | None:
        """The repository whose hooks an edit to `file_path` should run."""
        directory = next((parent for parent in file_path.parents if parent.is_dir()), None)
        top = git(directory, "rev-parse", "--show-toplevel") if directory else None
        if top is None:
            return None
        repo = next((repo for repo in self.repos() if repo.path == Path(top).resolve()), None)
        # Claude Code already runs the start repository's edit hooks for its worktrees.
        if self.root_loads_natively and repo in Repo(self.root).worktrees():
            return None
        return repo
