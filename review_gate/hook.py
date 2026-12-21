"""Claude Code hook entry point: reads a hook payload on stdin, writes hook output on stdout."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from claude_code import handle, session_id
from gate import GateConfig, ReviewGate, RunCounts

CONFIG = Path(__file__).resolve().parent / "config.json"
MARKER_DIRECTORY = Path(os.environ["CLAUDE_PLUGIN_DATA"]) / "review-gate"


def main() -> None:
    payload = json.load(sys.stdin)
    counts = RunCounts(MARKER_DIRECTORY, session_id(payload))
    output = handle(payload, ReviewGate(GateConfig.load(CONFIG), counts))
    if output:
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
