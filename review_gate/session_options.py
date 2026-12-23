import json
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path

from review_gate.plugin_options import PluginOptions
from review_gate.run_counts import DATA_DIRECTORY_VARIABLE


class SessionOptions:
    def __init__(self, environ: Mapping[str, str], session_id: str) -> None:
        directory = Path(environ[DATA_DIRECTORY_VARIABLE]) / "session-options"
        self._path = directory / f"{session_id}.json"

    def save(self, options: PluginOptions) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(asdict(options)))

    def saved(self) -> PluginOptions | None:
        if not self._path.exists():
            return None
        values = json.loads(self._path.read_text())
        return PluginOptions(values["max_runs"], tuple(values["required_skills"]))
