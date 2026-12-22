"""Run a command and turn its failure into an error that names it."""

import shlex
import subprocess


class CommandError(Exception):
    pass


def run(*command: str) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        raise CommandError(f"{command[0]} is not installed") from None
    if result.returncode:
        raise CommandError(f"`{shlex.join(command)}` failed: {result.stderr.strip()}")
    return result.stdout.strip()
