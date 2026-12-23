"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import logging
import os
import sys
from pathlib import Path

from target_repository import run_checks

logger = logging.getLogger(__name__)


def main() -> None:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return
    stop_stdin = sys.stdin.read()
    failures = run_checks(
        Path(os.environ["CLAUDE_PROJECT_DIR"]),
        session_start_stdin=_as_session_start(stop_stdin),
        stop_stdin=stop_stdin,
    )
    if failures:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(failures)}))


def _as_session_start(stop_stdin: str) -> str:
    return json.dumps(
        json.loads(stop_stdin) | {"hook_event_name": "SessionStart", "source": "startup"}
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("Running the repositories' hooks crashed")
        # Claude Code lets the agent stop when a Stop hook fails with any other code.
        sys.exit(2)
