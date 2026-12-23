"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import signal
import sys
import time

from hooks.claude.hook_input import HookInput
from repo_hooks import HookEvent, HookOutcome, RepoStopCheck, SessionRepositories, SetUpRecord

# Under the hook's timeout in hooks.json, so what was collected is still reported.
TIME_BUDGET_SECONDS = 1740


def _report(outcomes: list[HookOutcome]) -> None:
    output = {}
    if reasons := [outcome.block_reason for outcome in outcomes if outcome.block_reason]:
        output |= {"decision": "block", "reason": "\n\n".join(reasons)}
    if messages := [outcome.message for outcome in outcomes if outcome.message]:
        output["systemMessage"] = "\n".join(messages)
    if contexts := [outcome.context for outcome in outcomes if outcome.context]:
        output["hookSpecificOutput"] = {
            "hookEventName": HookEvent.STOP,
            "additionalContext": "\n\n".join(contexts),
        }
    if stop_reasons := [o.stop_reason for o in outcomes if o.stop_reason is not None]:
        output |= {"continue": False, "stopReason": "\n".join(stop_reasons)}
    if output:
        sys.stdout.write(json.dumps(output))


def main() -> None:
    # Exit through the exception handlers, which kill the running hook.
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(128 + signum))
    hook_input = HookInput.from_payload(json.load(sys.stdin))
    deadline = time.monotonic() + TIME_BUDGET_SECONDS
    outcomes = []
    for repository in SessionRepositories.from_environ(os.environ).repositories:
        record = SetUpRecord.for_session(os.environ, hook_input.session_id, repository.path)
        check = RepoStopCheck(repository, record, hook_input.payload, deadline)
        outcomes += check.outcomes()
    _report(outcomes)


if __name__ == "__main__":
    main()
