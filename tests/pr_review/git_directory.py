import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GitDirectory:
    path: Path

    def git(self, *arguments: str) -> None:
        command = ["git", "-C", str(self.path), *arguments]
        subprocess.run(command, check=True, capture_output=True)

    def commit(self, name: str) -> None:
        (self.path / name).write_text(name)
        self.git("add", name)
        self.git("commit", "-qm", name)
