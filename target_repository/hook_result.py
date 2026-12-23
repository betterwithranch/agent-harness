import json
from dataclasses import dataclass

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
        return self._output["reason"] if self._output.get("decision") == "block" else None

    @property
    def system_message(self) -> str | None:
        return self._output.get("systemMessage")

    @property
    def _output(self) -> dict:
        return json.loads(self.stdout) if self.stdout.startswith("{") else {}
