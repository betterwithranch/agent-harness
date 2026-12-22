import json
import os
import re
import sys
from pathlib import PurePosixPath

from hook_payload import HookPayload
from refusal import Refusal
from session_record import SessionRecord
from shell_command import ShellCommand

PUSH_SUBCOMMANDS = {"push", "send-pack"}
OTHER_USERS = {"sudo", "doas", "su", "runuser"}
ENVIRONMENT_BUILTINS = {"unset", "export", "env", "declare", "typeset"}
HOOK_SETTING = re.compile(
    r"(hook\.[\w-]+\.(enabled|event|command)|core\.hookspath)(=.*)?", re.IGNORECASE
)
NOT_SET_UP = Refusal(
    "the push checks weren't set up when this session started. Start a new session."
)


def is_push(command: ShellCommand) -> bool:
    return command.git_subcommand in PUSH_SUBCOMMANDS


def may_push(command: ShellCommand) -> bool:
    """Whether it can publish commits, through git or through `gh`."""
    words = command.words
    gh_creates = "gh" in words and "create" in words and ("pr" in words or "--push" in words)
    return is_push(command) or gh_creates


def changes_the_setup(command: ShellCommand) -> str | None:
    """How it would undo the hook for a push elsewhere on the line."""
    first = PurePosixPath(command.words[0]).name
    for word in command.words:
        is_variable = word.startswith("GIT_CONFIG")
        if is_variable and ("=" in word or first in ENVIRONMENT_BUILTINS):
            return "changing `GIT_CONFIG` variables"
        if command.git_at is not None and HOOK_SETTING.fullmatch(word):
            return "changing git's `hook.` or `core.hooksPath` settings"
    return None


def skips_on_the_push(command: ShellCommand) -> list[str]:
    git_at = command.git_at or 0
    before = [*command.wrappers, *command.words[:git_at]]
    names = [PurePosixPath(word).name for word in before]
    found = []
    if OTHER_USERS & set(names):
        found.append("running as another user")
    if "env" in names and any(
        word in ("-", "--ignore-environment") or re.fullmatch(r"-\w*i\w*", word)
        for word in before[names.index("env") + 1 :]
    ):
        found.append("clearing the environment")
    if "/" in command.words[git_at]:
        found.append("running git by its path")
    if any(word.startswith("--no-veri") for word in command.words):
        found.append("`--no-verify`")
    if command.git_subcommand == "send-pack":
        found.append("`git send-pack`")
    return found


def denial_reason(line: str, set_up: bool) -> str | None:
    commands = ShellCommand.all_in(line)
    if not set_up:
        return NOT_SET_UP.message_to_pass_on if any(map(may_push, commands)) else None
    pushes = [command for command in commands if is_push(command)]
    if not pushes:
        return None
    used = [skip for command in pushes for skip in skips_on_the_push(command)]
    used += [change for change in map(changes_the_setup, commands) if change]
    if not used:
        return None
    return Refusal(
        f"{', '.join(dict.fromkeys(used))} would skip the push checks. "
        "Run a plain `git push` as its own command."
    ).message


def main() -> None:
    payload = HookPayload.read(sys.stdin)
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
            output["systemMessage"] = NOT_SET_UP.message
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
