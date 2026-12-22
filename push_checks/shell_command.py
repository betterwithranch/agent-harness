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
    """One program's words, after those of any commands that start it, such as `sudo bash -c`."""

    words: tuple[str, ...]
    wrappers: tuple[str, ...] = ()

    @classmethod
    def all_in(cls, line: str, wrappers: tuple[str, ...] = ()) -> list["ShellCommand"]:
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
            command = cls(tuple(words), wrappers)
            commands.append(command)
            for index, script in command._scripts():
                commands += cls.all_in(script, wrappers + tuple(words[:index]))
        return commands

    def _scripts(self) -> list[tuple[int, str]]:
        """The command lines it hands to another shell, each with its position."""
        found = []
        for index, word in enumerate(self.words[1:], 1):
            before = [PurePosixPath(earlier).name for earlier in self.words[:index]]
            after_c = re.fullmatch(r"-\w*c", self.words[index - 1]) and SHELLS & set(before)
            if after_c or "eval" in before:
                found.append((index, word))
        return found

    @property
    def git_at(self) -> int | None:
        names = [PurePosixPath(word).name for word in self.words]
        return names.index("git") if "git" in names else None

    @property
    def git_subcommand(self) -> str | None:
        if self.git_at is None:
            return None
        rest = iter(self.words[self.git_at + 1 :])
        for word in rest:
            if word in GIT_OPTIONS_WITH_VALUE:
                next(rest, None)
            elif not word.startswith("-"):
                return word
        return None
