import json
from dataclasses import dataclass

from target_repository.hook import Hook
from target_repository.hook_event import HookEvent
from target_repository.claude_code_matcher import ClaudeCodeMatcher
from target_repository.repository import Repository


@dataclass(frozen=True)
class Hooks:
    groups_by_event: dict[str, list[dict]]

    @classmethod
    def from_repository(cls, repository: Repository) -> "Hooks":
        settings_file = repository.path / ".claude" / "settings.json"
        settings = json.loads(settings_file.read_text()) if settings_file.exists() else {}
        return cls(settings.get("hooks", {}))

    def for_event(self, event: HookEvent) -> list[Hook]:
        return [
            Hook(hook["command"])
            for group in self.groups_by_event.get(event.name, [])
            if event.is_matched_by(ClaudeCodeMatcher(group.get("matcher", "")))
            for hook in group["hooks"]
            if hook["type"] == "command"
        ]
