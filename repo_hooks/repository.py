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
        # Asked for, because `status.showUntrackedFiles=no` would hide new files.
        if self._git("status", "--porcelain", "--untracked-files=normal"):
            return True
        return self._git("rev-list", "--count", f"{ref}..HEAD") != "0"

    def committed_settings(self, ref: str) -> str:
        """The text committed at `ref`, so an edit in the working tree can't turn a check off."""
        answer = self._git(
            "cat-file", "--batch", "--follow-symlinks", stdin=f"{ref}:{SETTINGS_PATH}\n"
        )
        header, _, content = answer.partition("\n")
        if header.endswith(" missing"):
            return ""
        if header.split()[1:2] != ["blob"]:
            raise OSError(f"`{SETTINGS_PATH}` at {ref} does not lead to a file in the repository")
        return content

    def checked_out_settings(self) -> str:
        file = self.path / SETTINGS_PATH
        return file.read_text() if file.is_file() else ""

    def _git(self, *arguments: str, stdin: str | None = None) -> str:
        # Without optional locks, `status` can't make another process's git command fail.
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(self.path), *arguments],
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            raise OSError(result.stderr.strip())
        return result.stdout.strip()
