import json
import os
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from skill_run_tracking.run_count_tracker import RunCountTracker

PLUGIN_DATA_DIRECTORY_VARIABLE = "CLAUDE_PLUGIN_DATA"


@dataclass(frozen=True)
class RunCountStore:
    path: Path

    @classmethod
    def for_session(cls, environ: Mapping[str, str], session_id: str) -> "RunCountStore":
        return cls(
            Path(environ[PLUGIN_DATA_DIRECTORY_VARIABLE]) / "review-gate" / f"{session_id}.json"
        )

    def read(self) -> RunCountTracker:
        return (
            RunCountTracker(json.loads(self.path.read_text()))
            if self.path.exists()
            else RunCountTracker()
        )

    def write(self, run_count_tracker: RunCountTracker) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Replace the file whole: an interrupted write would leave JSON that no later hook can read.
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as temporary_file:
            temporary_path = Path(temporary_file.name)
        try:
            temporary_path.write_text(json.dumps(run_count_tracker.counts_by_skill))
            os.replace(temporary_path, self.path)
        finally:
            temporary_path.unlink(missing_ok=True)
