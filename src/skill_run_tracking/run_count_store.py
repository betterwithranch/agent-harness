import fcntl
import json
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from json_file import write_json_atomically

PLUGIN_DATA_DIRECTORY_VARIABLE = "CLAUDE_PLUGIN_DATA"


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
        write_json_atomically(self.path, counts_by_skill)
