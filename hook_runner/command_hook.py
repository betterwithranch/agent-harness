import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CommandHook:
    command: str

    def run(self, directory: Path, payload: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            self.command,
            shell=True,
            cwd=directory,
            env=os.environ | {"CLAUDE_PROJECT_DIR": str(directory)},
            input=payload,
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
