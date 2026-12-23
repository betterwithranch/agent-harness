import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from repo_hooks.command_hook import CommandHook


class HookEvent(str, Enum):
    SESSION_START = "SessionStart"
    STOP = "Stop"


@dataclass(frozen=True)
class HookSettings:
    """The hooks a repository's `.claude/settings.json` declares."""

    hooks: dict[str, list[dict]]

    @classmethod
    def from_repository(cls, repository: Path) -> "HookSettings":
        file = repository / ".claude" / "settings.json"
        return cls(json.loads(file.read_text()).get("hooks", {}) if file.exists() else {})

    def command_hooks(self, event: HookEvent) -> list[CommandHook]:
        return [
            CommandHook(hook["command"])
            for group in self.hooks.get(event.value, [])
            for hook in group["hooks"]
            if hook["type"] == "command"
        ]
