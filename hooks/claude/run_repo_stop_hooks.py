"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import sys

from hook_discovery import HookEvent, HookSettings, SessionRepositories
from hook_runner import CommandHook, StopDecision
from hooks.claude.claude_code_session import ClaudeCodeSession


def main() -> None:
    payload = sys.stdin.read()
    session = ClaudeCodeSession.from_environ(os.environ)
    if not session.is_cloud:
        return
    reasons = []
    for repository in SessionRepositories.from_start_directory(session.start_directory).paths:
        if session.runs_hooks_of(repository):
            continue
        settings = HookSettings.from_repository(repository)
        stop_commands = settings.commands(HookEvent.STOP)
        if not stop_commands:
            continue
        for command in settings.commands(HookEvent.SESSION_START):
            CommandHook(command).run(repository, payload)
        for command in stop_commands:
            result = CommandHook(command).run(repository, payload)
            if reason := StopDecision.from_result(result).block_reason:
                reasons.append(f"[{repository}] `{command}`:\n{reason}")
    if reasons:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(reasons)}))


if __name__ == "__main__":
    main()
