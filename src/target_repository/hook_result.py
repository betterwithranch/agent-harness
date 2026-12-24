import json
from dataclasses import dataclass
from functools import cached_property

BLOCKING_EXIT_CODE = 2


@dataclass(frozen=True)
class HookResult:
    exit_code: int
    stdout: str
    stderr: str

    @property
    def block_reason(self) -> str | None:
        if self.exit_code == BLOCKING_EXIT_CODE:
            return self.stderr.strip()
        return self._output.get("reason", "") if self._output.get("decision") == "block" else None

    @property
    def system_message(self) -> str | None:
        return self._output.get("systemMessage")

    @property
    def additional_context(self) -> str | None:
        return self._output.get("hookSpecificOutput", {}).get("additionalContext")

    @property
    def plain_output(self) -> str | None:
        if self.exit_code != 0 or self._json_object is not None:
            return None
        return self.stdout.strip() or None

    @property
    def _output(self) -> dict:
        return self._json_object or {}

    @cached_property
    def _json_object(self) -> dict | None:
        try:
            output = json.loads(self.stdout)
        except json.JSONDecodeError:
            return None
        return output if isinstance(output, dict) else None
