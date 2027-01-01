import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from json_file import write_json_atomically

MANAGED_SETTINGS_PATH = Path("/etc/claude-code/managed-settings.json")


@dataclass(frozen=True)
class ManagedSettings:
    path: Path

    def add_environment_variables(self, variables: Mapping[str, str]) -> None:
        settings = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        settings["env"] = {**settings.get("env", {}), **variables}
        write_json_atomically(self.path, settings)
