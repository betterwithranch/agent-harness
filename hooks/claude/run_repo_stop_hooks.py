"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import sys

from hook_discovery import HookEvent, HookSettings, RepositoriesWithSkippedHooks
from hook_runner import CommandHook


def main() -> None:
    payload = sys.stdin.read()
    reasons = []
    for repository in RepositoriesWithSkippedHooks.from_environ(os.environ).paths:
        settings = HookSettings.from_repository(repository)
        stop_commands = settings.commands(HookEvent.STOP)
        if not stop_commands:
            continue
        for command in settings.commands(HookEvent.SESSION_START):
            CommandHook(command).run_for_block_reason(repository, payload)
        for command in stop_commands:
            if reason := CommandHook(command).run_for_block_reason(repository, payload):
                reasons.append(f"[{repository}] `{command}`:\n{reason}")
    if reasons:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(reasons)}))


if __name__ == "__main__":
    main()
