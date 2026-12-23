"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import sys
from pathlib import Path

from hook_discovery import DeclaredHooks, HookEvent, SessionRepositories
from hook_runner import CommandHook
from hooks.claude.stop_decision import StopDecision


def main() -> None:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return
    payload = sys.stdin.read()
    start_directory = Path(os.environ["CLAUDE_PROJECT_DIR"])
    block_reasons = []
    for repository in SessionRepositories.from_start_directory(start_directory).paths:
        declared_hooks = DeclaredHooks.from_repository(repository)
        stop_commands = declared_hooks.shell_commands(HookEvent.STOP)
        if not stop_commands:
            continue
        for command in declared_hooks.shell_commands(HookEvent.SESSION_START):
            CommandHook(command).run(repository, payload)
        for command in stop_commands:
            result = CommandHook(command).run(repository, payload)
            if block_reason := StopDecision.from_result(result).block_reason:
                block_reasons.append(f"[{repository}] `{command}`:\n{block_reason}")
    if block_reasons:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(block_reasons)}))


if __name__ == "__main__":
    main()
