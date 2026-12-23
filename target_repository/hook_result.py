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
        output = json.loads(self.stdout) if self.stdout.startswith("{") else {}
        return output["reason"] if output.get("decision") == "block" else None
