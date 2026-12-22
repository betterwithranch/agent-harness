import subprocess

from command_error import CommandError


def git(subcommand: str, *arguments: str, stdin: bytes | None = None) -> bytes:
    # A push sends the original objects, never their local replacements.
    command = ["git", "--no-replace-objects", subcommand, *arguments]
    result = subprocess.run(command, input=stdin, capture_output=True, check=False)
    if result.returncode:
        raise CommandError(f"git {subcommand}", result.returncode)
    return result.stdout
