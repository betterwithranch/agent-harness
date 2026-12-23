import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

PLUGIN_ROOT = Path(__file__).resolve().parents[1]


class HookProcess:
    def __init__(self, module: ModuleType, environ: dict[str, str]) -> None:
        self._command = [sys.executable, str(PLUGIN_ROOT), module.__name__]
        self._environ = environ

    def run(self, payload: dict[str, object]) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            self._command,
            input=json.dumps(payload),
            env=self._environ,
            capture_output=True,
            text=True,
            check=False,
        )
