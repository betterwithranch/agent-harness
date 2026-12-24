from collections.abc import Mapping
from dataclasses import dataclass

from skill_run_tracking.run_count_store import RunCountStore


@dataclass(frozen=True)
class RunCountTracker:
    run_count_store: RunCountStore

    @classmethod
    def for_session(cls, environ: Mapping[str, str], session_id: str) -> "RunCountTracker":
        return cls(RunCountStore.for_session(environ, session_id))

    def count_of(self, skill_name: str) -> int:
        return self.run_count_store.read().get(skill_name, 0)

    def add_run(self, skill_name: str) -> int:
        with self.run_count_store.exclusive_access():
            counts_by_skill = self.run_count_store.read()
            run_count = counts_by_skill.get(skill_name, 0) + 1
            self.run_count_store.write(counts_by_skill | {skill_name: run_count})
        return run_count
