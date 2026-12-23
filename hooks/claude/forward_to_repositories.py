"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import logging
import os
import sys
from pathlib import Path

from target_repository import forward_event

logger = logging.getLogger(__name__)


def main() -> None:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return
    stdin = sys.stdin.read()
    block_reasons = forward_event(
        Path(os.environ["CLAUDE_PROJECT_DIR"]),
        event=json.loads(stdin)["hook_event_name"],
        stdin=stdin,
    )
    if block_reasons:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(block_reasons)}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("Running the repositories' hooks crashed")
        # Claude Code lets the agent stop when a Stop hook fails with any other code.
        sys.exit(2)
