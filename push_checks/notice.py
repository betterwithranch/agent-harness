from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import review_gate_on_sys_path  # noqa: F401
from private_atomic_file import PrivateAtomicFile

# How a git hook that is given no arguments learns where to leave its notice.
NOTICE_VARIABLE = "AGENT_HARNESS_NOTICE"


@dataclass(frozen=True)
class Notice:
    """A message for the user from a git hook, which only a Claude Code hook can show them."""

    path: Path

    @classmethod
    def beside(cls, record_path: Path) -> "Notice":
        return cls(record_path.with_suffix(".notice"))

    def leave(self, message: str) -> None:
        # The push is refused whether or not the user's copy can be written.
        with suppress(OSError):
            PrivateAtomicFile(self.path).write(message)

    def take(self) -> str | None:
        # Parallel commands can take it at once, so it may go between any two steps.
        try:
            message = self.path.read_text()
        except OSError:
            return None
        self.path.unlink(missing_ok=True)
        return message
