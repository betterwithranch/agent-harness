import json
import os
import sys

from hook_payload import HookPayload
from refusal import Refusal
from session_record import SessionRecord
from shell_command import ShellCommand

NOT_SET_UP = Refusal(
    "the push checks weren't set up when this session started. Start a new session."
)


def may_push(command: ShellCommand) -> bool:
    """Whether it can publish commits, through git or through `gh`."""
    words = command.words
    gh_creates = "gh" in words and "create" in words and ("pr" in words or "--push" in words)
    return command.git_subcommand in {"push", "send-pack"} or gh_creates


def main() -> None:
    payload = HookPayload.read(sys.stdin)
    if SessionRecord.path_for(os.environ, payload.session_id).exists():
        return
    if any(map(may_push, ShellCommand.all_in(payload.command))):
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": NOT_SET_UP.message_to_pass_on,
        }
        output = {"systemMessage": NOT_SET_UP.message, "hookSpecificOutput": decision}
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
