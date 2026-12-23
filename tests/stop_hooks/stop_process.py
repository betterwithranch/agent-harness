import json
import subprocess
import sys

import run_repo_hooks


class StopProcess:
    """The Stop hook run as Claude Code runs it."""

    def __init__(self, environ: dict[str, str]) -> None:
        self._environ = environ

    def run(self) -> dict[str, str]:
        result = subprocess.run(
            [sys.executable, run_repo_hooks.__file__],
            input=json.dumps({"hook_event_name": "Stop", "session_id": "session-1"}),
            env=self._environ,
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout or "{}")
