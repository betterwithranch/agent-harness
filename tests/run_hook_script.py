import json
import subprocess
import sys
from types import ModuleType


def run_hook_script(
    module: ModuleType, payload: dict[str, object]
) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(
        [sys.executable, module.__file__],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
