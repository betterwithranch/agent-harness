"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import logging
import os
import sys
from pathlib import Path

from target_repository import HookEvent, run_hooks

logger = logging.getLogger(__name__)

# Claude Code reads exit code 2 as each event allows, so a crash needs no event-specific answer.
CRASH_EXIT_CODE = 2


def main() -> int:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return 0
    event = HookEvent.from_stdin(sys.stdin.read())
    answer = run_hooks(Path(os.environ["CLAUDE_PROJECT_DIR"]), event)
    output = {}
    if answer.block_reasons:
        output |= {"decision": "block", "reason": "\n\n".join(answer.block_reasons)}
    if answer.system_messages:
        output["systemMessage"] = "\n\n".join(answer.system_messages)
    if answer.contexts:
        output["hookSpecificOutput"] = {
            "hookEventName": event.name,
            "additionalContext": "\n\n".join(answer.contexts),
        }
    if output:
        sys.stdout.write(json.dumps(output))
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        logger.exception("Running the repositories' hooks crashed")
        exit_code = CRASH_EXIT_CODE
    sys.exit(exit_code)
