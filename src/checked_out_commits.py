import subprocess
from pathlib import Path

from target_repository.repository import Repository


def _find_checked_out_commit(directory: Path) -> str:
    return subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()


def find_checked_out_commits(directory: Path) -> list[str]:
    if commit := _find_checked_out_commit(directory):
        return [commit]
    commits = (
        _find_checked_out_commit(repository.path) for repository in Repository.all_in(directory)
    )
    return [commit for commit in commits if commit]
