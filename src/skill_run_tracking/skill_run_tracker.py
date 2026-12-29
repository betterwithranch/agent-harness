from collections.abc import Mapping
from dataclasses import dataclass

from skill_run_tracking.skill_run_store import SkillRunStore


@dataclass(frozen=True)
class SkillRunTracker:
    skill_run_store: SkillRunStore

    @classmethod
    def for_session(cls, environ: Mapping[str, str], session_id: str) -> "SkillRunTracker":
        return cls(SkillRunStore.for_session(environ, session_id))

    def _runs_of(self, skill_name: str) -> list[list[str]]:
        return self.skill_run_store.read().get(skill_name, [])

    def count_of(self, skill_name: str) -> int:
        return len(self._runs_of(skill_name))

    def commits_seen_by(self, skill_name: str) -> set[str]:
        return {commit for run in self._runs_of(skill_name) for commit in run}

    def add_run(self, skill_name: str, checked_out_commits: list[str]) -> int:
        with self.skill_run_store.exclusive_access():
            runs_by_skill = self.skill_run_store.read()
            runs = [*runs_by_skill.get(skill_name, []), checked_out_commits]
            self.skill_run_store.write(runs_by_skill | {skill_name: runs})
        return len(runs)
