"""Recognise which git subcommands a shell command runs."""

import re

QUOTED = re.compile(r""" "(?:\\.|[^"\\])*" | '[^']*' """, re.VERBOSE)


def unquoted(command: str) -> str:
    """Empty every quoted string, so that text given to a command isn't read as a command."""
    return QUOTED.sub('""', command)


def runs_git(command: str, subcommand: str) -> bool:
    # Global options such as `-C dir` or `-c key=value` may come before the subcommand.
    pattern = rf"\bgit(?:\s+-[Cc]\s+\S+|\s+-\S+)*\s+{subcommand}(?![\w.-])"
    return bool(re.search(pattern, unquoted(command)))
