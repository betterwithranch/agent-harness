from dataclasses import dataclass, field


@dataclass
class RunCountTracker:
    counts_by_skill: dict[str, int] = field(default_factory=dict)

    def count_of(self, skill_name: str) -> int:
        return self.counts_by_skill.get(skill_name, 0)

    def add_run(self, skill_name: str) -> int:
        self.counts_by_skill[skill_name] = self.count_of(skill_name) + 1
        return self.counts_by_skill[skill_name]
