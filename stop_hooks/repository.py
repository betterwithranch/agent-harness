"""A git checkout in the session, and what its default branch says about it."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BRANCH_REFS = tuple(f"refs/remotes/origin/{name}" for name in ("HEAD", "main", "master"))
SETTINGS_PATH = ".claude/settings.json"


@dataclass(frozen=True)
class Repository:
    path: Path

    def default_ref(self) -> str | None:
        refs = self._git("for-each-ref", "--format=%(refname)", *DEFAULT_BRANCH_REFS).split()
        return next((ref for ref in DEFAULT_BRANCH_REFS if ref in refs), None)

    def has_changes(self, ref: str) -> bool:
        """Uncommitted changes, or commits that `ref` doesn't have."""
        if self._git("status", "--porcelain", "--untracked-files=normal"):
            return True
        return self._git("rev-list", "--count", f"{ref}..HEAD") != "0"

    def settings(self, ref: str) -> dict:
        """As committed at `ref`, so an edit in the working tree can't turn a check off."""
        if not self._git("ls-tree", ref, "--", SETTINGS_PATH):
            return {}
        return json.loads(self._git("show", f"{ref}:{SETTINGS_PATH}"))

    def has_settings_file(self) -> bool:
        return (self.path / SETTINGS_PATH).is_file()

    def git_dir(self) -> Path:
        return Path(self._git("rev-parse", "--absolute-git-dir"))

    def _git(self, *arguments: str) -> str:
        return subprocess.run(
            ["git", "-C", str(self.path), *arguments], capture_output=True, text=True, check=True
        ).stdout.strip()
