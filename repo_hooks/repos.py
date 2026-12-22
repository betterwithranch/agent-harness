"""Find the session's repositories, and say which may run hooks and which have changed."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

GITHUB_ORIGIN = re.compile(
    r"^(?:https://(?:[^@/]+@)?|ssh://git@|git@)github\.com[:/](?P<owner>[^/]+)/"
)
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

    def owner(self) -> str | None:
        match = GITHUB_ORIGIN.match(git(self.path, "config", "remote.origin.url") or "")
        return match["owner"] if match else None

    def default_ref(self) -> str | None:
        for ref in DEFAULT_BRANCH_REFS:
            if git(self.path, "rev-parse", "--verify", "--quiet", ref) is not None:
                return ref
        return None

    def settings(self) -> dict[str, object]:
        """`.claude/settings.json` as committed on the default branch, not the working tree."""
        ref = self.default_ref()
        text = git(self.path, "show", f"{ref}:.claude/settings.json") if ref else None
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
    trusted_owners: frozenset[str]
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
                native = self.root_loads_natively and repo.path == self.root
                if not native and self._trusted(repo):
                    found[repo.path] = repo
        return list(found.values())

    def repo_of(self, file_path: Path) -> Repo | None:
        directory = next((parent for parent in file_path.parents if parent.is_dir()), None)
        top = git(directory, "rev-parse", "--show-toplevel") if directory else None
        if top is None:
            return None
        return next((repo for repo in self.repos() if repo.path == Path(top).resolve()), None)

    def _trusted(self, repo: Repo) -> bool:
        owner = repo.owner()
        return owner is not None and owner.lower() in self.trusted_owners
