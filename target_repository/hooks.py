import json
from dataclasses import dataclass
from enum import Enum

from target_repository.hook import Hook
from target_repository.repository import Repository


class HookEvent(str, Enum):
    SESSION_START = "SessionStart"
    STOP = "Stop"


@dataclass(frozen=True)
class Hooks:
    groups_by_event: dict[str, list[dict]]

    @classmethod
    def from_repository(cls, repository: Repository) -> "Hooks":
        settings_file = repository.path / ".claude" / "settings.json"
        return cls(
            json.loads(settings_file.read_text()).get("hooks", {}) if settings_file.exists() else {}
        )

    def on(self, event: HookEvent) -> list[Hook]:
        groups = self.groups_by_event.get(event.value, [])
        return [Hook(hook["command"]) for group in groups for hook in group["hooks"]]
