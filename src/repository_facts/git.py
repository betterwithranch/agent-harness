import subprocess
from pathlib import Path


def run_git(
    repository_path: Path, *arguments: str, check: bool = True, **options: object
) -> "subprocess.CompletedProcess[str]":
    command = ["git", *arguments]
    return subprocess.run(
        command, cwd=repository_path, capture_output=True, text=True, check=check, **options
    )


def list_git_output_lines(repository_path: Path, *arguments: str) -> list[str]:
    return run_git(repository_path, *arguments).stdout.splitlines()
