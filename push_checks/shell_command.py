import re
import shlex
from dataclasses import dataclass
from pathlib import PurePosixPath

PUNCTUATION = "();<>|&\n"
SHELLS = {"sh", "bash", "zsh", "dash"}
# Global options of git whose value is the next word.
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}


@dataclass(frozen=True)
class ShellCommand:
    """One program and its arguments."""

    words: tuple[str, ...]

    @classmethod
    def all_in(cls, line: str) -> list["ShellCommand"]:
        lexer = shlex.shlex(line, posix=True, punctuation_chars=PUNCTUATION)
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        lexer.commenters = ""
        try:
            tokens = list(lexer)
        except ValueError:
            # An unmatched quote, as in a comment or a here-document.
            tokens = line.replace("\n", " ; ").split()
        groups: list[list[str]] = [[]]
        for token in tokens:
            separates = set(token) <= set(PUNCTUATION) and not set(token) & set("<>")
            if separates:
                groups.append([])
            else:
                groups[-1].append(token)
        commands = []
        for words in filter(None, groups):
            command = cls(tuple(words))
            commands.append(command)
            for script in command._scripts():
                commands += cls.all_in(script)
        return commands

    def _scripts(self) -> list[str]:
        """The command lines it hands to another shell."""
        found = []
        for index, word in enumerate(self.words[1:], 1):
            before = [PurePosixPath(earlier).name for earlier in self.words[:index]]
            after_c = re.fullmatch(r"-\w*c", self.words[index - 1]) and SHELLS & set(before)
            if after_c or "eval" in before:
                found.append(word)
        return found

    @property
    def git_subcommand(self) -> str | None:
        names = [PurePosixPath(word).name for word in self.words]
        if "git" not in names:
            return None
        rest = iter(self.words[names.index("git") + 1 :])
        for word in rest:
            if word in GIT_OPTIONS_WITH_VALUE:
                next(rest, None)
            elif not word.startswith("-"):
                return word
        return None
