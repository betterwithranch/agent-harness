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


def refusal_for(command: str, session_id: str) -> Refusal | None:
    # Only a push is touched: no other command may fail because of the checks.
    if not may_push(command):
        return None
    record_path = SessionRecord.path_for(os.environ, session_id)
    if not record_path.exists():
        return NOT_SET_UP
    try:
        # The git hook gets no plugin settings, so a push carries the current ones to it.
        SessionRecord.from_environ(session_id, os.environ).write(record_path)
    except OSError as error:
        return Refusal(
            f"the current settings couldn't be saved for the push check ({error.strerror}). Free "
            "up disk space or make the plugin's data folder writable, then push again."
        )
    return None


def main() -> None:
    payload = HookPayload.read(sys.stdin)
    refusal = refusal_for(payload.command, payload.session_id)
    if refusal:
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": refusal.message_to_pass_on,
        }
        output = {"systemMessage": refusal.message, "hookSpecificOutput": decision}
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
