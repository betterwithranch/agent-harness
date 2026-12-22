import subprocess

from command_failure import CommandFailure


class GitError(Exception):
    """Names only the subcommand: the arguments can hold the credentials in a remote's URL."""

    def __init__(self, subcommand: str, status: int) -> None:
        super().__init__(CommandFailure(f"git {subcommand}", status).message)


def git(subcommand: str, *arguments: str, stdin: bytes | None = None) -> bytes:
    # A push sends the original objects, never their local replacements.
    command = ["git", "--no-replace-objects", subcommand, *arguments]
    result = subprocess.run(command, input=stdin, capture_output=True, check=False)
    if result.returncode:
        raise GitError(subcommand, result.returncode)
    return result.stdout
