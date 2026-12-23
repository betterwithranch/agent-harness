import json
import subprocess
from dataclasses import dataclass

BLOCKING_EXIT_CODE = 2


@dataclass(frozen=True)
class StopDecision:
    block_reason: str | None = None

    @classmethod
    def from_result(cls, result: "subprocess.CompletedProcess[str]") -> "StopDecision":
        if result.returncode == BLOCKING_EXIT_CODE:
            return cls(result.stderr.strip())
        output = json.loads(result.stdout) if result.stdout.startswith("{") else {}
        return cls(output.get("reason", "") if output.get("decision") == "block" else None)
