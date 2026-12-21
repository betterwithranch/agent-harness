"""Decide whether a session may push, from how often it has run its review skills.

Knows nothing of Claude Code: it works on skill names and shell commands.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

QUOTED = re.compile(r""" "(?:\\.|[^"\\])*" | '[^']*' """, re.VERBOSE)
# `git push`, allowing global options such as `-C dir` or `-c key=value` before `push`.
PUSH_COMMAND = re.compile(r"\bgit(?:\s+-[Cc]\s+\S+|\s+-\S+)*\s+push(?![\w.-])")


@dataclass(frozen=True)
class GateConfig:
    max_runs: int
    required_skills: tuple[str, ...]

    @classmethod
    def load(cls, path: Path) -> GateConfig:
        data = json.loads(path.read_text())
        return cls(max_runs=data["max_runs"], required_skills=tuple(data["required_skills"]))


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
class MissingReviews:
    skills: tuple[str, ...]
    max_runs: int

    @property
    def message(self) -> str:
        names = ", ".join(f"/{skill}" for skill in self.skills)
        return (
            f"Before pushing, run {names} in this session and fix what it finds. "
            f"Run each at most {self.max_runs} times."
        )


class RunCounts:
    """How many times each skill has run in one session, kept in a file between hooks."""

    def __init__(self, directory: Path, session_id: str) -> None:
        self._path = directory / f"{session_id}.json"
        self._runs: dict[str, int] = (
            json.loads(self._path.read_text()) if self._path.exists() else {}
        )

    def of(self, skill: str) -> int:
        return self._runs.get(skill, 0)

    def add(self, skill: str) -> int:
        self._runs[skill] = self.of(skill) + 1
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._runs))
        return self._runs[skill]


class ReviewGate:
    def __init__(self, config: GateConfig, counts: RunCounts) -> None:
        self._config = config
        self._counts = counts

    def skill_ran(self, skill: str) -> RunCapReached | None:
        if skill not in self._config.required_skills:
            return None
        runs = self._counts.add(skill)
        if runs < self._config.max_runs:
            return None
        return RunCapReached(skill, runs, self._config.max_runs)

    def push_blocked(self, command: str) -> MissingReviews | None:
        if not PUSH_COMMAND.search(QUOTED.sub('""', command)):
            return None
        missing = tuple(s for s in self._config.required_skills if not self._counts.of(s))
        return MissingReviews(missing, self._config.max_runs) if missing else None
