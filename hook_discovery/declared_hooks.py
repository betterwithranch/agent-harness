import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class HookEvent(str, Enum):
    SESSION_START = "SessionStart"
    STOP = "Stop"


@dataclass(frozen=True)
class DeclaredHooks:
    groups_by_event: dict[str, list[dict]]

    @classmethod
    def from_repository(cls, repository: Path) -> "DeclaredHooks":
        settings_file = repository / ".claude" / "settings.json"
        return cls(
            json.loads(settings_file.read_text()).get("hooks", {}) if settings_file.exists() else {}
        )

    def shell_commands(self, event: HookEvent) -> list[str]:
        return [
            hook["command"]
            for group in self.groups_by_event.get(event.value, [])
            for hook in group["hooks"]
            if hook["type"] == "command"
        ]
