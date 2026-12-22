import json
import os
import re
import sys

from hook_payload import HookPayload
from session_record import SessionRecord

GIT = re.compile(r"\bgit\b")
PUSH = re.compile(r"(?<!\bstash )\b(push|send-pack)\b")
BYPASSES = {
    r"--no-veri": "`--no-verify`",
    r"\bsend-pack\b": "`git send-pack`",
    r"\b(sudo|doas|runuser|su)\b": "running as another user",
    r"/git\b(?=[^;&|\n]*\b(push|send-pack)\b)": "running git by its path",
    r"\bcore\.hooksPath\b": "changing git's `core.hooksPath`",
    r"\bGIT_CONFIG": "changing `GIT_CONFIG` variables",
    r"\bhook\.[\w-]+\.(enabled|event|command)\b": "changing git's `hook.` settings",
    r"\benv\s+(-\S+\s+)*(-i\b|-\s|--ignore-environment)": "clearing the environment",
}


NOT_SET_UP = (
    "Push blocked: the push checks weren't set up when this session started. Start a new session."
)


def pushes(command: str) -> bool:
    # One pass each: a single pattern would rescan a long command from every `git` in it.
    git = GIT.search(command)
    return bool(git and PUSH.search(command, git.end()))


def denial_reason(command: str, set_up: bool) -> str | None:
    if not set_up:
        return f"{NOT_SET_UP} Tell the user."
    used = [
        name for pattern, name in BYPASSES.items() if re.search(pattern, command, re.IGNORECASE)
    ]
    if not used:
        return None
    return (
        f"Push blocked: {', '.join(used)} would skip the push checks. "
        "Run a plain `git push` as its own command."
    )


def main() -> None:
    payload = HookPayload.read(sys.stdin)
    if not pushes(payload.command):
        return
    set_up = SessionRecord.path_for(os.environ, payload.session_id).exists()
    reason = denial_reason(payload.command, set_up)
    if reason:
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
        output: dict[str, object] = {"hookSpecificOutput": decision}
        if not set_up:
            output["systemMessage"] = NOT_SET_UP
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
