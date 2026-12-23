import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

BLOCKING_EXIT_CODE = 2


@dataclass(frozen=True)
class CommandHook:
    command: str

    def run(self, repository: Path, payload: str) -> str | None:
        """Why the agent must keep working, if the hook says it must."""
        result = subprocess.run(
            self.command,
            shell=True,
            cwd=repository,
            env=os.environ | {"CLAUDE_PROJECT_DIR": str(repository)},
            input=payload,
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        if result.returncode == BLOCKING_EXIT_CODE:
            return result.stderr.strip()
        output = json.loads(result.stdout) if result.stdout.startswith("{") else {}
        return output.get("reason", "") if output.get("decision") == "block" else None
