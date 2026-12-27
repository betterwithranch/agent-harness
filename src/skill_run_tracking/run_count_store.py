import fcntl
import json
import os
import tempfile
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

PLUGIN_DATA_DIRECTORY_VARIABLE = "CLAUDE_PLUGIN_DATA"
SESSION_ID_VARIABLE = "CLAUDE_CODE_SESSION_ID"


@dataclass(frozen=True)
class RunCountStore:
    path: Path

    @classmethod
    def for_session(cls, environ: Mapping[str, str], session_id: str) -> "RunCountStore":
        return cls(
            Path(environ[PLUGIN_DATA_DIRECTORY_VARIABLE]) / "review-gate" / f"{session_id}.json"
        )

    @contextmanager
    def exclusive_access(self) -> Iterator[None]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Not the counts file: write() replaces it, and a waiter would lock the discarded one.
        with self.path.with_suffix(".lock").open("a") as lock_file:
            fcntl.flock(lock_file, fcntl.LOCK_EX)
            yield

    def read(self) -> dict[str, int]:
        return json.loads(self.path.read_text()) if self.path.exists() else {}

    def write(self, counts_by_skill: dict[str, int]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Replace the file whole: an interrupted write would leave JSON that no later hook can read.
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as temporary_file:
            temporary_path = Path(temporary_file.name)
        try:
            temporary_path.write_text(json.dumps(counts_by_skill))
            os.replace(temporary_path, self.path)
        finally:
            temporary_path.unlink(missing_ok=True)
