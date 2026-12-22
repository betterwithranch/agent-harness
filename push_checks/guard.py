import json
import os
import re
import sys

from hook_payload import HookPayload
from refusal import Refusal
from session_record import SessionRecord

# A session that isn't set up is broken already, so this errs towards denying.
MAY_PUSH = re.compile(r"push|send-pack|\bgh\b.*\b(create|new)\b", re.DOTALL)
NOT_SET_UP = Refusal(
    "the push checks weren't set up when this session started, so every command that mentions a "
    "push is refused. Start a new session. If it happens again, check that `git` and `python3` "
    "are on PATH."
)


def may_push(command: str) -> bool:
    """Whether it may publish commits, through git or through `gh`."""
    return bool(MAY_PUSH.search(command.replace("\\\n", "")))


def main() -> None:
    payload = HookPayload.read(sys.stdin)
    record_path = SessionRecord.path_for(os.environ, payload.session_id)
    if record_path.exists():
        # The git hook gets no plugin settings, so each command carries the current ones to it.
        SessionRecord.from_environ(payload.session_id, os.environ).write(record_path)
        return
    if may_push(payload.command):
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": NOT_SET_UP.message_to_pass_on,
        }
        output = {"systemMessage": NOT_SET_UP.message, "hookSpecificOutput": decision}
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
