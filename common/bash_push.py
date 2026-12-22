"""Recognise a `git push` in a shell command."""

import re

QUOTED = re.compile(r""" "(?:\\.|[^"\\])*" | '[^']*' """, re.VERBOSE)
# `git push`, allowing global options such as `-C dir` or `-c key=value` before `push`.
PUSH_COMMAND = re.compile(r"\bgit(?:\s+-[Cc]\s+\S+|\s+-\S+)*\s+push(?![\w.-])")


def unquoted(command: str) -> str:
    """Empty every quoted string, so that text given to a command isn't read as a command."""
    return QUOTED.sub('""', command)


def is_push(command: str) -> bool:
    return bool(PUSH_COMMAND.search(unquoted(command)))
