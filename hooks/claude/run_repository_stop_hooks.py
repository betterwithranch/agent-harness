"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import sys
from pathlib import Path

from hooks.claude.stop_decision import StopDecision
from target_repository import HookEvent, Hooks, Repository


def main() -> None:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return
    payload = sys.stdin.read()
    start_directory = Path(os.environ["CLAUDE_PROJECT_DIR"])
    block_reasons = []
    for repository in Repository.all_in(start_directory):
        hooks = Hooks.from_repository(repository)
        stop_hooks = hooks.on(HookEvent.STOP)
        if not stop_hooks:
            continue
        for hook in hooks.on(HookEvent.SESSION_START):
            hook.run(repository, payload)
        for hook in stop_hooks:
            result = hook.run(repository, payload)
            if block_reason := StopDecision.from_result(result).block_reason:
                block_reasons.append(f"[{repository.path}] `{hook.command}`:\n{block_reason}")
    if block_reasons:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(block_reasons)}))


if __name__ == "__main__":
    main()
