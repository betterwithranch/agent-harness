from collections.abc import Mapping
from dataclasses import dataclass

from skill_run_tracking.skill_run_store import SkillRunStore


@dataclass(frozen=True)
class SkillRunTracker:
    skill_run_store: SkillRunStore

    @classmethod
    def for_session(cls, environ: Mapping[str, str], session_id: str) -> "SkillRunTracker":
        return cls(SkillRunStore.for_session(environ, session_id))

    def runs_of(self, skill_name: str) -> list[str]:
        """The commit checked out at each run, empty where there was none."""
        return self.skill_run_store.read().get(skill_name, [])

    def add_run(self, skill_name: str, checked_out_commit: str) -> None:
        with self.skill_run_store.exclusive_access():
            runs_by_skill = self.skill_run_store.read()
            runs = [*runs_by_skill.get(skill_name, []), checked_out_commit]
            self.skill_run_store.write(runs_by_skill | {skill_name: runs})
