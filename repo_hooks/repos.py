"""Find the session's repositories, and say which may run hooks and which have changed."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping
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

    def origin(self) -> str:
        """The URL of `origin`, or an empty string without one."""
        return git(self.path, "config", "remote.origin.url") or ""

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


def checkouts(root: Path) -> list[Repo]:
    """`root` when it is a repository, or else the repositories directly under it."""
    if (root / ".git").exists():
        return [Repo(root)]
    return [Repo(path) for path in sorted(root.iterdir()) if (path / ".git").exists()]


class SessionRepos:
    """The checkouts a session was given, kept in a file between hooks.

    These are the ones present when it started and the ones attached to it later. A repository
    cloned during the session is neither, so its hooks don't run.
    """

    def __init__(self, directory: Path, session_id: str) -> None:
        self._path = directory / f"{session_id}.repos.json"

    def recorded(self) -> dict[str, str] | None:
        """Each checkout's path and origin, or None when the session's start wasn't recorded."""
        return json.loads(self._path.read_text()) if self._path.exists() else None

    def record_start(self, repos: list[Repo]) -> None:
        """Only the first call counts: a resume or restart must not adopt later clones."""
        if self.recorded() is None:
            self._write({str(repo.path): repo.origin() for repo in repos})

    def attach(self, directory: Path) -> None:
        top = git(directory, "rev-parse", "--show-toplevel")
        if top:
            repo = Repo(Path(top).resolve())
            self._write((self.recorded() or {}) | {str(repo.path): repo.origin()})

    def _write(self, checkouts: dict[str, str]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(checkouts))


@dataclass(frozen=True)
class Session:
    """The repositories whose hooks this plugin runs."""

    root: Path
    recorded: Mapping[str, str]
    root_loads_natively: bool

    def repos(self) -> list[Repo]:
        """The recorded checkouts that still have their origin, worktrees included."""
        found: dict[Path, Repo] = {}
        for path, origin in self.recorded.items():
            checkout = Repo(Path(path))
            if not checkout.path.is_dir() or checkout.origin() != origin:
                continue
            for repo in checkout.worktrees():
                if not (self.root_loads_natively and repo.path == self.root):
                    found[repo.path] = repo
        return list(found.values())

    def repo_of(self, file_path: Path) -> Repo | None:
        directory = next((parent for parent in file_path.parents if parent.is_dir()), None)
        top = git(directory, "rev-parse", "--show-toplevel") if directory else None
        if top is None:
            return None
        return next((repo for repo in self.repos() if repo.path == Path(top).resolve()), None)
