import subprocess
from pathlib import Path


def find_checked_out_commit(directory: Path) -> str:
    return subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
