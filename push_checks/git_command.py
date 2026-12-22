import subprocess

from command_failure import CommandFailure


class GitError(Exception):
    """Names only the subcommand: the arguments can hold the credentials in a remote's URL."""

    def __init__(self, subcommand: str, status: int) -> None:
        super().__init__(CommandFailure(f"git {subcommand}", status).message)


def git(subcommand: str, *arguments: str) -> bytes:
    command = ["git", subcommand, *arguments]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode:
        raise GitError(subcommand, result.returncode)
    return result.stdout
