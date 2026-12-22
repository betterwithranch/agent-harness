"""State the plugin's hooks keep for one session, as JSON in one file."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


class SessionFile:
    def __init__(self, directory: Path, session_id: str) -> None:
        self.path = directory / f"{session_id}.json"

    def load(self) -> dict[str, object]:
        """The saved state, or an empty one if there is none."""
        return json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self, state: dict[str, object]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Replace the file whole: an interrupted write would leave JSON that no later hook can read.
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as file:
            temporary = Path(file.name)
        try:
            temporary.write_text(json.dumps(state))
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)
