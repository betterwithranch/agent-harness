import json
import os
import sys

from push_hook_registration_record import PushHookRegistrationRecord

UNREGISTERED_PUSH_HOOKS_NOTICE = (
    "agent-harness did not set up its git push checks in this session, such as when the plugin "
    "was installed or updated after it started. Run /clear or start a new session. If you see "
    "this again, its SessionStart hook is failing: run `claude --debug` to see the error."
)


def main() -> None:
    session_id = json.load(sys.stdin)["session_id"]
    if not PushHookRegistrationRecord.for_session(os.environ, session_id).exists():
        block = {"decision": "block", "reason": UNREGISTERED_PUSH_HOOKS_NOTICE}
        sys.stdout.write(json.dumps(block))


if __name__ == "__main__":
    main()
