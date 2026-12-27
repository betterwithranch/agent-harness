import re
import shlex
import subprocess
from dataclasses import dataclass

from diff_error import DiffError


def without_credentials(text: str) -> str:
    return re.sub(r"://[^/\s]*@", "://", text)


@dataclass(frozen=True)
class Command:
    program: str

    def __call__(self, *arguments: str) -> str:
        command = [self.program, *arguments]
        try:
            result = subprocess.run(
                command, capture_output=True, encoding="utf-8", errors="replace", check=False
            )
        except FileNotFoundError as error:
            raise DiffError(str(error)) from error
        if result.returncode:
            message = f"`{shlex.join(command)}` failed: {result.stderr.strip()}"
            raise DiffError(without_credentials(message))
        return result.stdout.strip()
