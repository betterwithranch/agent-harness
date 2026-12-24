import json
from dataclasses import dataclass
from pathlib import Path

from target_repository.matcher import Matcher

_MATCHED_FIELD_BY_EVENT = {"PostToolUse": "tool_name", "SessionStart": "source"}


@dataclass(frozen=True)
class HookEvent:
    name: str
    matched_value: str | None
    edited_file: Path | None
    stdin: str

    @classmethod
    def from_stdin(cls, stdin: str) -> "HookEvent":
        payload = json.loads(stdin)
        name = payload["hook_event_name"]
        matched_field = _MATCHED_FIELD_BY_EVENT.get(name)
        edited_file = payload.get("tool_input", {}).get("file_path")
        return cls(
            name=name,
            matched_value=payload[matched_field] if matched_field else None,
            edited_file=Path(edited_file) if edited_file else None,
            stdin=stdin,
        )

    @property
    def can_block(self) -> bool:
        return self.name != "SessionStart"

    @property
    def takes_plain_output_as_context(self) -> bool:
        return self.name == "SessionStart"

    def selects(self, matcher: Matcher) -> bool:
        return self.matched_value is None or matcher.matches(self.matched_value)

    def concerns(self, directory: Path) -> bool:
        return self.edited_file is None or self.edited_file.is_relative_to(directory)
