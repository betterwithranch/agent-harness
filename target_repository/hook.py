import os
import subprocess
from dataclasses import dataclass

from target_repository.repository import Repository


@dataclass(frozen=True)
class Hook:
    command: str

    def run(self, repository: Repository, payload: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            self.command,
            shell=True,
            cwd=repository.path,
            env=os.environ | {"CLAUDE_PROJECT_DIR": str(repository.path)},
            input=payload,
            capture_output=True,
            text=True,
            check=False,
        )
