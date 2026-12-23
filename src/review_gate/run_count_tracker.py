from dataclasses import dataclass, field


@dataclass
class RunCountTracker:
    by_skill: dict[str, int] = field(default_factory=dict)

    def count_of(self, skill: str) -> int:
        return self.by_skill.get(skill, 0)

    def add_run(self, skill: str) -> int:
        self.by_skill[skill] = self.count_of(skill) + 1
        return self.by_skill[skill]
