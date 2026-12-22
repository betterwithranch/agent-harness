from dataclasses import dataclass
from pathlib import Path

import review_gate_path  # noqa: F401
from whole_file import WholeFile


@dataclass(frozen=True)
class Notice:
    """A message for the user from a git hook, which only a Claude Code hook can show them."""

    path: Path

    @classmethod
    def beside(cls, record_path: Path) -> "Notice":
        return cls(record_path.with_suffix(".notice"))

    def leave(self, message: str) -> None:
        WholeFile(self.path).write(message)

    def take(self) -> str | None:
        if not self.path.exists():
            return None
        message = self.path.read_text()
        self.path.unlink(missing_ok=True)
        return message
