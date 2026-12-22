import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

import review_gate_on_sys_path  # noqa: F401
from config import DATA_DIRECTORY, gate_variables
from private_atomic_file import PrivateAtomicFile


@dataclass(frozen=True)
class SessionRecord:
    """What the `SessionStart` hook leaves for the hooks that run outside Claude Code."""

    session_id: str
    environ: dict[str, str]

    @classmethod
    def from_environ(cls, session_id: str, environ: Mapping[str, str]) -> "SessionRecord":
        carried = {name: environ[name] for name in gate_variables() if name in environ}
        return cls(session_id, carried)

    @classmethod
    def read(cls, path: Path) -> "SessionRecord":
        return cls(**json.loads(path.read_text()))

    @staticmethod
    def path_for(environ: Mapping[str, str], session_id: str) -> Path:
        return Path(environ[DATA_DIRECTORY]) / "push-checks" / f"{session_id}.json"

    def write(self, path: Path) -> None:
        PrivateAtomicFile(path).write(json.dumps(asdict(self)))
