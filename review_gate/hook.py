"""Claude Code hook entry point."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from claude_code import gate_config, handle, session_id
from gate import ReviewGate, RunCounts

MANIFEST = Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json"
RUN_COUNTS_DIRECTORY = Path(os.environ["CLAUDE_PLUGIN_DATA"]) / "review-gate"


def main() -> None:
    payload = json.load(sys.stdin)
    counts = RunCounts(RUN_COUNTS_DIRECTORY, session_id(payload))
    config = gate_config(json.loads(MANIFEST.read_text()), os.environ)
    output = handle(payload, ReviewGate(config, counts))
    if output:
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
