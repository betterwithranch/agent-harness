import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path

DATA_DIRECTORY_VARIABLE = "CLAUDE_PLUGIN_DATA"


def data_folder(environ: Mapping[str, str], name: str) -> Path:
    return Path(environ[DATA_DIRECTORY_VARIABLE]) / name


def session_file(folder: Path, session_id: str) -> Path:
    return folder / f"{session_id}.json"


class RunCounts:
    def __init__(self, directory: Path, session_id: str) -> None:
        self._path = session_file(directory, session_id)
        self._counts: dict[str, int] = (
            json.loads(self._path.read_text()) if self._path.exists() else {}
        )

    @classmethod
    def for_session(cls, environ: Mapping[str, str], session_id: str) -> "RunCounts":
        return cls(data_folder(environ, "review-gate"), session_id)

    def count_of(self, skill: str) -> int:
        return self._counts.get(skill, 0)

    def increment(self, skill: str) -> int:
        self._counts[skill] = self.count_of(skill) + 1
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # Replace the file whole: an interrupted write would leave JSON that no later hook can read.
        with tempfile.NamedTemporaryFile(dir=self._path.parent, delete=False) as file:
            temporary = Path(file.name)
        try:
            temporary.write_text(json.dumps(self._counts))
            os.replace(temporary, self._path)
        finally:
            temporary.unlink(missing_ok=True)
        return self._counts[skill]
