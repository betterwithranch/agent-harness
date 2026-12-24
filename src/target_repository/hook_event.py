import json
from dataclasses import dataclass
from pathlib import Path

from target_repository.claude_code_matcher import ClaudeCodeMatcher

_MATCHER_FIELD_BY_EVENT = {"PostToolUse": "tool_name", "SessionStart": "source"}


@dataclass(frozen=True)
class HookEvent:
    name: str
    matcher_value: str | None
    edited_file: Path | None
    input_json: str

    @classmethod
    def from_json(cls, input_json: str) -> "HookEvent":
        payload = json.loads(input_json)
        name = payload["hook_event_name"]
        matcher_field = _MATCHER_FIELD_BY_EVENT.get(name)
        edited_file = payload.get("tool_input", {}).get("file_path")
        return cls(
            name=name,
            matcher_value=payload[matcher_field] if matcher_field else None,
            edited_file=Path(edited_file) if edited_file else None,
            input_json=input_json,
        )

    @property
    def can_block(self) -> bool:
        return self.name != "SessionStart"

    @property
    def takes_plain_output_as_context(self) -> bool:
        return self.name == "SessionStart"

    def is_matched_by(self, matcher: ClaudeCodeMatcher) -> bool:
        return self.matcher_value is None or matcher.matches(self.matcher_value)

    def applies_to(self, directory: Path) -> bool:
        return self.edited_file is None or self.edited_file.is_relative_to(directory)
