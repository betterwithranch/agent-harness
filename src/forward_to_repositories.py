"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import logging
import os
import sys
from pathlib import Path

from target_repository import BLOCKING_EXIT_CODE, HookEvent, run_hooks

logger = logging.getLogger(__name__)


def main() -> int:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return 0
    event = HookEvent.from_json(sys.stdin.read())
    answer = run_hooks(Path(os.environ["CLAUDE_PROJECT_DIR"]), event)
    output = {}
    if answer.block_reasons:
        output |= {"decision": "block", "reason": "\n\n".join(answer.block_reasons)}
    if answer.system_messages:
        output["systemMessage"] = "\n\n".join(answer.system_messages)
    if answer.additional_contexts:
        output["hookSpecificOutput"] = {
            "hookEventName": event.name,
            "additionalContext": "\n\n".join(answer.additional_contexts),
        }
    if output:
        sys.stdout.write(json.dumps(output))
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        logger.exception("Running the repositories' hooks crashed")
        exit_code = BLOCKING_EXIT_CODE
    sys.exit(exit_code)
