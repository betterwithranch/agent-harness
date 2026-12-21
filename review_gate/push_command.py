"""Tell whether a shell command pushes with git.

Reads the command text only, so a push made by a script or a configured alias is not seen.
"""

from __future__ import annotations

import re
import shlex

SHELLS = frozenset({"bash", "sh", "zsh", "dash"})
GIT_OPTIONS_WITH_VALUE = frozenset(
    {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
)
HEREDOC = re.compile(
    r"^(?P<opening>[^\n]*?<<-?[ \t]*(?P<quote>['\"]?)(?P<tag>\w+)(?P=quote)[^\n]*)\n"
    r".*?^[ \t]*(?P=tag)$",
    re.DOTALL | re.MULTILINE,
)
SHELL_WORD = re.compile(rf"\b(?:{'|'.join(sorted(SHELLS))})\b")
SUBSTITUTION = re.compile(r"\$\((?P<dollar>.*)\)|`(?P<backtick>[^`]*)`", re.DOTALL)
UNREADABLE_PUSH = re.compile(r"\bgit\b.*\bpush\b", re.DOTALL)


def pushes(command: str) -> bool:
    try:
        words = shell_words(HEREDOC.sub(drop_data_heredoc, command))
    except ValueError:
        return UNREADABLE_PUSH.search(command) is not None
    return any(runs_push(words, position) for position in range(len(words)))


def drop_data_heredoc(heredoc: re.Match[str]) -> str:
    """Keep a heredoc a shell runs; drop one that is only data, such as a commit message."""
    return heredoc[0] if SHELL_WORD.search(heredoc["opening"]) else heredoc["opening"]


def shell_words(command: str) -> list[str]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&`")
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def runs_push(words: list[str], position: int) -> bool:
    """Whether the word at `position` starts a push or holds a command that does."""
    word, rest = words[position], words[position + 1 :]
    program = word.rsplit("/", 1)[-1]
    if program == "git":
        return git_pushes(rest)
    if program in SHELLS:
        script = shell_script(rest)
        return script is not None and pushes(script)
    return any(pushes(s["dollar"] or s["backtick"] or "") for s in SUBSTITUTION.finditer(word))


def git_pushes(arguments: list[str]) -> bool:
    aliases: dict[str, str] = {}
    remaining = iter(arguments)
    for argument in remaining:
        if argument in GIT_OPTIONS_WITH_VALUE:
            name, _, value = next(remaining, "").partition("=")
            if argument == "-c" and name.startswith("alias."):
                aliases[name.removeprefix("alias.")] = value
        elif not argument.startswith("-"):
            return argument == "push" or alias_pushes(aliases.get(argument, ""))
    return False


def alias_pushes(expansion: str) -> bool:
    if expansion.startswith("!"):
        return pushes(expansion.removeprefix("!"))
    return expansion.split()[:1] == ["push"]


def shell_script(arguments: list[str]) -> str | None:
    """The command string given to a shell's `-c`, if it has one."""
    takes_script = False
    for argument in arguments:
        if not argument.startswith("-"):
            return argument if takes_script else None
        takes_script = takes_script or (not argument.startswith("--") and "c" in argument)
    return None
