import shlex
import subprocess
from dataclasses import dataclass


class CommandError(Exception):
    pass


@dataclass(frozen=True)
class Command:
    program: str

    def __call__(self, *arguments: str) -> str:
        command = [self.program, *arguments]
        result = subprocess.run(command, capture_output=True, encoding="utf-8", check=False)
        if result.returncode:
            raise CommandError(f"`{shlex.join(command)}` failed: {result.stderr.strip()}")
        return result.stdout.strip()
