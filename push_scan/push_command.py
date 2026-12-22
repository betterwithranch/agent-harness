"""Find the pushes in a shell command: where each one runs and what it was given.

Knows nothing of repositories: it only reads the command's words.
"""

import re
import shlex
from dataclasses import dataclass
from pathlib import Path

# Git subcommands that add no commits and move no branch, so they are safe before a push.
READ_ONLY = frozenset(
    [
        "add",
        "blame",
        "cat-file",
        "describe",
        "diff",
        "fetch",
        "grep",
        "log",
        "ls-files",
        "ls-remote",
        "remote",
        "rev-list",
        "rev-parse",
        "shortlog",
        "show",
        "status",
    ]
)
BRANCH_LISTING = frozenset({"--show-current", "--list", "-a", "-r", "-v", "-vv"})
PUSH_OPTIONS_WITH_VALUE = frozenset({"-o", "--push-option", "--receive-pack", "--exec", "--repo"})
# Text the shell doesn't run. Quoted strings are matched so that nothing inside them is.
# A heredoc's body is text given to a command, such as a file being written.
UNRUN = re.compile(
    r"""(?P<quoted> "(?:\\.|[^"\\])*" | '[^']*' | \\. )
      | (?<![^\s;&|()]) \#[^\n]*
      | (?<!<) (?P<heredoc> <<(?!<)-?[ \t]*(?P<q>["']?)(?P<word>\w+)(?P=q)[^\n]* )
        \n .*? ^[ \t]*(?P=word)$
    """,
    re.DOTALL | re.MULTILINE | re.VERBOSE,
)


class Unreadable(Exception):
    """The command pushes in a way that can't be checked before it runs."""


@dataclass(frozen=True)
class Push:
    directory: Path
    options: tuple[str, ...]
    remote: str | None
    refspecs: tuple[str, ...]


def pushes_in(command: str, directory: Path) -> list[Push]:
    pushes = []
    changes_history = False
    outer_directories = []
    for words in simple_commands(command):
        if words == ["("]:
            outer_directories.append(directory)
            continue
        if words == [")"]:
            directory = outer_directories.pop() if outer_directories else directory
            continue
        if words and words[0] in ("cd", "pushd"):
            directory = changed_directory(directory, words[1:])
            continue
        # Anywhere in the words, so that `timeout 60 git push` and `then git push` count.
        start = next((i for i, word in enumerate(words) if Path(word).name == "git"), None)
        if start is None:
            continue
        directory_of_git, subcommand, arguments = git_parts(directory, words[start + 1 :])
        if subcommand == "push":
            if changes_history:
                raise Unreadable(
                    "Run `git push` as its own command. This one changes commits or branches "
                    "first, so what it would push can't be scanned yet."
                )
            pushes.append(push_from(directory_of_git, arguments))
        elif subcommand and not leaves_history(subcommand, arguments):
            changes_history = True
    return pushes


def leaves_history(subcommand: str, arguments: list[str]) -> bool:
    if subcommand == "branch":
        return set(arguments) <= BRANCH_LISTING
    return subcommand in READ_ONLY


def simple_commands(command: str) -> list[list[str]]:
    """Split on shell operators, keeping parentheses and dropping what isn't run."""
    text = UNRUN.sub(
        lambda found: found["quoted"] or found["heredoc"] or "", command.replace("\\\n", " ")
    )
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError as error:
        if re.search(r"\bgit\b[^\n;&|]*\bpush\b", text):
            raise Unreadable(
                "This command can't be parsed. Run `git push` as its own command."
            ) from error
        return []
    commands: list[list[str]] = [[]]
    redirected = False
    for token in tokens:
        if not set(token) <= set(";&|()<>\n"):
            if not redirected:
                commands[-1].append(token)
        elif "<" in token or ">" in token:
            # `2>&1`: the descriptor before the redirection is not an argument.
            if commands[-1] and commands[-1][-1].isdigit():
                commands[-1].pop()
            redirected = True
        else:
            commands.extend([mark] for mark in token if mark in "()")
            commands.append([])
            redirected = False
    return commands


def changed_directory(directory: Path, arguments: list[str]) -> Path:
    target = arguments[0] if arguments else "~"
    changed = directory / Path(target).expanduser()
    if target == "-" or not changed.is_dir():
        raise Unreadable(
            f"Can't tell which repository `cd {target}` leads to. "
            "Run `git push` as its own command from the repository."
        )
    return changed


def git_parts(directory: Path, words: list[str]) -> tuple[Path, str | None, list[str]]:
    """Read git's global options to reach the subcommand and its arguments."""
    index = 0
    while index < len(words) and words[index].startswith("-"):
        if words[index] == "-C":
            directory = changed_directory(directory, words[index + 1 : index + 2])
        elif words[index].startswith(("--git-dir", "--work-tree")) and "push" in words:
            raise Unreadable("Push from inside the repository, without --git-dir or --work-tree.")
        index += 2 if words[index] in ("-C", "-c") else 1
    if index >= len(words):
        return directory, None, []
    return directory, words[index], words[index + 1 :]


def push_from(directory: Path, arguments: list[str]) -> Push:
    options, positionals = [], []
    words = iter(arguments)
    for word in words:
        if word in PUSH_OPTIONS_WITH_VALUE:
            value = next(words, "")
            if word == "--repo":
                positionals.insert(0, value)
        elif word.startswith("-"):
            options.append(word)
        else:
            positionals.append(word)
    remote = positionals[0] if positionals else None
    return Push(directory, tuple(options), remote, tuple(positionals[1:]))
