import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from private_atomic_file import PrivateAtomicFile
from private_data import VARIABLES


@dataclass(frozen=True)
class SessionRecord:
    """What the `SessionStart` hook leaves for the hooks that run outside Claude Code."""

    session_id: str
    environ: dict[str, str]

    @classmethod
    def from_environ(cls, session_id: str, environ: Mapping[str, str]) -> "SessionRecord":
        carried = {
            name: value
            for name, value in environ.items()
            if name in VARIABLES or name.startswith("CLAUDE_PLUGIN_")
        }
        return cls(session_id, carried)

    @classmethod
    def read(cls, path: Path) -> "SessionRecord":
        record = json.loads(path.read_text())
        return cls(record["session_id"], record["environ"])

    @staticmethod
    def path_for(environ: Mapping[str, str], session_id: str) -> Path:
        return Path(environ["CLAUDE_PLUGIN_DATA"]) / "push-checks" / f"{session_id}.json"

    def write(self, path: Path) -> None:
        # It holds the user's private values, which only a `PrivateAtomicFile` keeps to the owner.
        PrivateAtomicFile(path).write(
            json.dumps({"session_id": self.session_id, "environ": self.environ})
        )
