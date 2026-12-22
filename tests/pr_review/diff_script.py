import subprocess
import sys
from pathlib import Path

from git_directory import GitDirectory

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "pr-review" / "scripts" / "get_diff.py"


class DiffScript:
    def run(self, directory: GitDirectory, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments],
            cwd=directory.path,
            capture_output=True,
            text=True,
            check=False,
        )

    def lines(self, directory: GitDirectory, *arguments: str) -> list[str]:
        return self.run(directory, *arguments).stdout.splitlines()
