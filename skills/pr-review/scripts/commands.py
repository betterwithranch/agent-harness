import shlex
import subprocess
from dataclasses import dataclass

from errors import DiffError


@dataclass(frozen=True)
class Command:
    program: str

    def __call__(self, *arguments: str) -> str:
        command = [self.program, *arguments]
        result = subprocess.run(
            command, capture_output=True, encoding="utf-8", errors="replace", check=False
        )
        if result.returncode:
            raise DiffError(f"`{shlex.join(command)}` failed: {result.stderr.strip()}")
        return result.stdout.strip()
