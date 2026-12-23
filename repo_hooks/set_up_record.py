import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path

DATA_DIRECTORY_VARIABLE = "CLAUDE_PLUGIN_DATA"


class SetUpRecord:
    """The set-up commands that have succeeded for one repository in one session."""

    def __init__(self, directory: Path, session_id: str, repository: Path) -> None:
        self._path = directory / session_id / f"{repository.name}.json"

    @classmethod
    def for_session(
        cls, environ: Mapping[str, str], session_id: str, repository: Path
    ) -> "SetUpRecord":
        directory = Path(environ[DATA_DIRECTORY_VARIABLE]) / "repo-stop-hooks"
        return cls(directory, session_id, repository)

    def has(self, command: str) -> bool:
        return command in self._load()

    def add(self, command: str) -> None:
        commands = [*self._load(), command]
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # Replace the file whole: an interrupted write would leave JSON that no later hook can read.
        with tempfile.NamedTemporaryFile(dir=self._path.parent, delete=False) as file:
            temporary = Path(file.name)
        try:
            temporary.write_text(json.dumps(commands))
            os.replace(temporary, self._path)
        finally:
            temporary.unlink(missing_ok=True)

    def _load(self) -> list[str]:
        # Read when asked, so an unreadable record is one repository's error.
        return json.loads(self._path.read_text()) if self._path.exists() else []
