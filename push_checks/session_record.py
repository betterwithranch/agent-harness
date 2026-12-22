import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import review_gate_on_sys_path  # noqa: F401
from config import DATA_DIRECTORY, GATE_VARIABLES
from private_atomic_file import PrivateAtomicFile


@dataclass(frozen=True)
class SessionRecord:
    """What the `SessionStart` hook leaves for the hooks that run outside Claude Code."""

    session_id: str
    environ: dict[str, str]

    @classmethod
    def from_environ(cls, session_id: str, environ: Mapping[str, str]) -> "SessionRecord":
        carried = {name: environ[name] for name in GATE_VARIABLES if name in environ}
        return cls(session_id, carried)

    @classmethod
    def read(cls, path: Path) -> "SessionRecord":
        record = json.loads(path.read_text())
        return cls(record["session_id"], record["environ"])

    @staticmethod
    def path_for(environ: Mapping[str, str], session_id: str) -> Path:
        return Path(environ[DATA_DIRECTORY]) / "push-checks" / f"{session_id}.json"

    def write(self, path: Path) -> None:
        PrivateAtomicFile(path).write(
            json.dumps({"session_id": self.session_id, "environ": self.environ})
        )
