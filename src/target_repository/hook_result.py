import json
from dataclasses import dataclass
from functools import cached_property

from target_repository.answer import Answer
from target_repository.hook_event import HookEvent

BLOCKING_EXIT_CODE = 2


@dataclass(frozen=True)
class HookResult:
    exit_code: int
    stdout: str
    stderr: str

    def to_answer(self, event: HookEvent, label: str) -> Answer:
        labelled_block_reasons = _format_labelled(label, self.block_reason)
        plain_output = self.plain_output if event.takes_plain_output_as_context else None
        return Answer(
            block_reasons=labelled_block_reasons if event.can_block else [],
            system_messages=([] if event.can_block else labelled_block_reasons)
            + _format_labelled(label, self.system_message),
            additional_contexts=_format_labelled(label, self.additional_context, plain_output),
        )

    @property
    def block_reason(self) -> str | None:
        if self.exit_code == BLOCKING_EXIT_CODE:
            return self.stderr.strip()
        return (
            self._json_fields.get("reason", "")
            if self._json_fields.get("decision") == "block"
            else None
        )

    @property
    def system_message(self) -> str | None:
        return self._json_fields.get("systemMessage")

    @property
    def additional_context(self) -> str | None:
        return self._json_fields.get("hookSpecificOutput", {}).get("additionalContext")

    @property
    def plain_output(self) -> str | None:
        if self.exit_code != 0 or self._json_output is not None:
            return None
        return self.stdout.strip() or None

    @property
    def _json_fields(self) -> dict:
        return self._json_output or {}

    @cached_property
    def _json_output(self) -> dict | None:
        try:
            output = json.loads(self.stdout)
        except json.JSONDecodeError:
            return None
        return output if isinstance(output, dict) else None


def _format_labelled(label: str, *texts: str | None) -> list[str]:
    return [f"{label}:\n{text}" for text in texts if text is not None]
