from collections.abc import Mapping
from pathlib import Path

from review_gate.run_counts import DATA_DIRECTORY_VARIABLE


class SessionStartUpgradeNotice:
    def __init__(self, environ: Mapping[str, str], session_id: str) -> None:
        self._path = Path(environ[DATA_DIRECTORY_VARIABLE]) / "upgrade-required" / session_id

    def record(self, message: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(message, encoding="utf-8")

    def withdraw(self) -> None:
        self._path.unlink(missing_ok=True)

    def read(self) -> str | None:
        return self._path.read_text(encoding="utf-8") if self._path.exists() else None
