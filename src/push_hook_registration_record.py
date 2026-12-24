from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE


@dataclass(frozen=True)
class PushHookRegistrationRecord:
    path: Path

    @classmethod
    def for_session(
        cls, environ: Mapping[str, str], session_id: str
    ) -> "PushHookRegistrationRecord":
        directory = Path(environ[PLUGIN_DATA_DIRECTORY_VARIABLE]) / "push-hook-registrations"
        return cls(directory / session_id)

    def exists(self) -> bool:
        return self.path.exists()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch()

    def delete(self) -> None:
        self.path.unlink(missing_ok=True)
