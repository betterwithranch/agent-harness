"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import sys

from repo_hooks import HookEvent, HookSettings, SessionRepositories


def main() -> None:
    payload = sys.stdin.read()
    reasons = []
    for repository in SessionRepositories.from_environ(os.environ).paths:
        settings = HookSettings.from_repository(repository)
        stop_hooks = settings.command_hooks(HookEvent.STOP)
        if not stop_hooks:
            continue
        for set_up_hook in settings.command_hooks(HookEvent.SESSION_START):
            set_up_hook.run(repository, payload)
        for hook in stop_hooks:
            if reason := hook.run(repository, payload):
                reasons.append(f"[{repository}] `{hook.command}`:\n{reason}")
    if reasons:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(reasons)}))


if __name__ == "__main__":
    main()
