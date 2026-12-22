"""Decide whether a session may push, from what its review skills have seen.

It reads no hook payloads: it works on skill names, shell commands and directories.
"""

import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from changes import Change, changes, paths, repository

# A here-document's body, which is text, not commands.
HEREDOC = re.compile(
    r"""<<-?[ \t]*(['"]?)(\w+)\1[^\n]*\n(?P<body>.*?^[ \t]*\2$)""", re.MULTILINE | re.DOTALL
)
QUOTED = re.compile(r""" "(?:\\.|[^"\\])*" | '[^']*' """, re.VERBOSE)
# `git push`, allowing global options such as `-C dir` or `-c key=value` before `push`.
PUSH_COMMAND = re.compile(r"\bgit(?:\s+-[Cc]\s+\S+|\s+-\S+)*\s+push(?![\w.-])")
CD = re.compile(r"\bcd\s+([^\s;&|)]+)")
GIT_C = re.compile(r"\s-C\s+([^\s;&|)]+)")


@dataclass(frozen=True)
class GateConfig:
    max_runs: int
    required_skills: tuple[str, ...]


@dataclass(frozen=True)
class RunCapReached:
    skill: str
    runs: int
    max_runs: int

    @property
    def message(self) -> str:
        return (
            f"`{self.skill}` has run {self.runs} times, the cap of {self.max_runs} runs. "
            "Don't run it again. Fix what it found, or report what remains."
        )


@dataclass(frozen=True)
class NotCounted:
    skill: str

    @property
    def message(self) -> str:
        return (
            f"This `{self.skill}` run doesn't count toward a push: there are no changes to review "
            "in the current directory. Run it from inside the repository you're changing."
        )


def slash_command(skill: str) -> str:
    """How to ask for a skill. Without the option, `/code-review` lists only some findings."""
    return f"/{skill} --max-findings all" if skill == "code-review" else f"/{skill}"


@dataclass(frozen=True)
class MissingReviews:
    skills: tuple[str, ...]

    @property
    def message(self) -> str:
        names = ", then ".join(map(slash_command, self.skills))
        return f"Before pushing, run {names} from inside the repository and fix what they find."


@dataclass(frozen=True)
class UnseenChanges:
    paths: tuple[str, ...]
    skill: str | None

    @property
    def message(self) -> str:
        unseen = f"No review has seen the current content of: {', '.join(self.paths)}."
        if self.skill:
            return f"{unseen} Run {slash_command(self.skill)}, fix what it finds, then push."
        return (
            f"{unseen} Every review has reached its run cap, so don't push. "
            "Tell the user what is unreviewed."
        )


@dataclass(frozen=True)
class UnknownRepository:
    directory: Path

    @property
    def message(self) -> str:
        return (
            f"Can't check this push: {self.directory} is not a git repository. "
            "Push with `git -C <repository path> push`."
        )


Denial = MissingReviews | UnseenChanges | UnknownRepository


def blank(match: re.Match[str]) -> str:
    """Filler for the match, or for its `body` group, keeping every later position the same."""
    group = "body" if "body" in match.re.groupindex else 0
    start, end = (position - match.start() for position in match.span(group))
    return match[0][:start] + "_" * (end - start) + match[0][end:]


def push_directories(command: str, cwd: Path) -> list[Path]:
    """The directory each `git push` in the command runs in, following `cd` and `git -C`."""
    # Blank out text with same-length filler, so positions still match the command.
    masked = QUOTED.sub(blank, HEREDOC.sub(blank, command))
    directories = []
    for push in PUSH_COMMAND.finditer(masked):
        directory = cwd
        # Every earlier `cd` applies, but `-C` only as an option of the push itself.
        changes_of_directory = [
            *CD.finditer(masked, 0, push.start()),
            *GIT_C.finditer(masked, push.start(), push.end()),
        ]
        for change in changes_of_directory:
            argument = command[change.start(1) : change.end(1)].strip("\"'")
            directory /= os.path.expanduser(os.path.expandvars(argument))
        directories.append(directory)
    return directories


class ReviewLog:
    """The reviews one session has run in each repository, kept in a file between hooks."""

    def __init__(self, directory: Path, session_id: str) -> None:
        self._path = directory / f"{session_id}.json"
        self._reviews: dict[str, list[dict]] = (
            json.loads(self._path.read_text()) if self._path.exists() else {}
        )

    def of(self, repo: Path) -> list[tuple[str, set[Change]]]:
        """Each review's skill and the changes it saw, oldest first."""
        return [
            (run["skill"], {tuple(change) for change in run["seen"]})
            for run in self._reviews.get(str(repo), [])
        ]

    def add(self, repo: Path, skill: str, seen: set[Change]) -> None:
        run = {"skill": skill, "seen": sorted(seen)}
        self._reviews.setdefault(str(repo), []).append(run)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # Replace the file whole: an interrupted write would leave JSON that no later hook can read.
        with tempfile.NamedTemporaryFile(dir=self._path.parent, delete=False) as file:
            temporary = Path(file.name)
        try:
            temporary.write_text(json.dumps(self._reviews))
            os.replace(temporary, self._path)
        finally:
            temporary.unlink(missing_ok=True)


def runs_of(skill: str, reviews: list[tuple[str, set[Change]]]) -> int:
    return sum(ran == skill for ran, _ in reviews)


class ReviewGate:
    def __init__(self, config: GateConfig, log: ReviewLog) -> None:
        self._config = config
        self._log = log

    def skill_started(self, skill: str, cwd: Path) -> RunCapReached | NotCounted | None:
        if skill not in self._config.required_skills:
            return None
        repo = repository(cwd)
        seen = changes(repo) if repo else set()
        if not seen:
            return NotCounted(skill)
        self._log.add(repo, skill, seen)
        runs = runs_of(skill, self._reviews_of(repo, seen))
        if runs < self._config.max_runs:
            return None
        return RunCapReached(skill, runs, self._config.max_runs)

    def push_blocked(self, command: str, cwd: Path) -> Denial | None:
        for directory in push_directories(command, cwd):
            repo = repository(directory)
            if not repo:
                return UnknownRepository(directory)
            denial = self._denial(repo)
            if denial:
                return denial
        return None

    def _reviews_of(self, repo: Path, current: set[Change]) -> list[tuple[str, set[Change]]]:
        """The runs that saw any of the files now changed; others reviewed earlier work."""
        files = paths(current)
        return [(skill, seen) for skill, seen in self._log.of(repo) if files & paths(seen)]

    def _denial(self, repo: Path) -> MissingReviews | UnseenChanges | None:
        current = changes(repo)
        if not current or not self._config.required_skills:
            return None
        reviews = self._reviews_of(repo, current)
        # The required skills must appear among the runs in their configured order.
        ran = iter([skill for skill, _ in reviews])
        for position, skill in enumerate(self._config.required_skills):
            if skill not in ran:
                return MissingReviews(self._config.required_skills[position:])
        unseen = current.difference(*(seen for _, seen in reviews))
        if not unseen:
            return None
        # The last required skill is preferred: it runs after the ones that edit.
        available = (
            skill
            for skill in reversed(self._config.required_skills)
            if runs_of(skill, reviews) < self._config.max_runs
        )
        return UnseenChanges(tuple(sorted(paths(unseen))), next(available, None))
