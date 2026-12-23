import json
from dataclasses import dataclass

from target_repository.hook import Hook
from target_repository.repository import Repository


@dataclass(frozen=True)
class Hooks:
    session_start: list[Hook]
    stop: list[Hook]

    @classmethod
    def from_repository(cls, repository: Repository) -> "Hooks":
        settings_file = repository.path / ".claude" / "settings.json"
        settings = json.loads(settings_file.read_text()) if settings_file.exists() else {}
        events = settings.get("hooks", {})
        return cls(
            session_start=_hooks_in(events.get("SessionStart", [])),
            stop=_hooks_in(events.get("Stop", [])),
        )


def _hooks_in(groups: list[dict]) -> list[Hook]:
    return [Hook(hook["command"]) for group in groups for hook in group["hooks"]]
