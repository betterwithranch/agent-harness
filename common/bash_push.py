"""Recognise which git subcommands a shell command runs."""

import re

QUOTED = re.compile(r""" "(?:\\.|[^"\\])*" | '[^']*' """, re.VERBOSE)
GLOBAL_OPTIONS = r"(?:\s+-[Cc]\s+\S+|\s+-\S+)*"


def unquoted(command: str) -> str:
    """Empty every quoted string, so that text given to a command isn't read as a command."""
    return QUOTED.sub('""', command)


def runs_git(command: str, subcommand: str) -> bool:
    pattern = rf"\bgit{GLOBAL_OPTIONS}\s+{subcommand}(?![\w.-])"
    return bool(re.search(pattern, unquoted(command)))
