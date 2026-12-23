import os
import subprocess
from dataclasses import dataclass

from target_repository.hook_result import HookResult
from target_repository.repository import Repository


@dataclass(frozen=True)
class Hook:
    command: str

    def run(self, repository: Repository, stdin: str) -> HookResult:
        process = subprocess.run(
            self.command,
            shell=True,
            cwd=repository.path,
            env=os.environ | {"CLAUDE_PROJECT_DIR": str(repository.path)},
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
        )
        return HookResult(process.returncode, process.stdout, process.stderr)
