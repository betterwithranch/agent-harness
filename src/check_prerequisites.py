import json
import os
import shutil
import subprocess
import sys

from minimum_git_version import format_git_upgrade_notice, is_git_version_below_minimum
from push_hook_registration_record import PushHookRegistrationRecord

UNREGISTERED_PUSH_HOOKS_NOTICE = (
    "agent-harness did not set up its git push checks in this session, such as when the plugin "
    "was installed or updated after it started. Run /clear or start a new session. If you see "
    "this again, its SessionStart hook is failing: run `claude --debug` to see the error."
)
MISSING_BETTERLEAKS_NOTICE = (
    "Install required: agent-harness needs Betterleaks to check pushes. On a Mac, run "
    "`brew install betterleaks` in a terminal. In a cloud environment, add "
    "`pip install betterleaks-cli` to its setup script and start a new session."
)


def find_git_upgrade_notice() -> str | None:
    version_output = subprocess.run(
        ["git", "--version"], capture_output=True, text=True, check=True
    ).stdout
    if is_git_version_below_minimum(version_output):
        return format_git_upgrade_notice(version_output)
    return None


def find_unregistered_push_hooks_notice(session_id: str) -> str | None:
    if PushHookRegistrationRecord.for_session(os.environ, session_id).exists():
        return None
    return UNREGISTERED_PUSH_HOOKS_NOTICE


def find_missing_betterleaks_notice() -> str | None:
    if shutil.which("betterleaks"):
        return None
    return MISSING_BETTERLEAKS_NOTICE


def main() -> None:
    session_id = json.load(sys.stdin)["session_id"]
    notices = [
        find_git_upgrade_notice(),
        find_unregistered_push_hooks_notice(session_id),
        find_missing_betterleaks_notice(),
    ]
    missing_prerequisite_notices = [notice for notice in notices if notice]
    if missing_prerequisite_notices:
        block = {"decision": "block", "reason": "\n".join(missing_prerequisite_notices)}
        sys.stdout.write(json.dumps(block))


if __name__ == "__main__":
    main()
