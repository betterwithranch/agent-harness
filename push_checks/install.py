import json
import os
import shlex
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

from betterleaks import SCANNER
from hook_payload import HookPayload
from missing_prerequisites import (
    MINIMUM_GIT,
    MINIMUM_SCANNER,
    MISSING_SCANNER_MESSAGE,
    OLD_GIT_MESSAGE,
    OLD_SCANNER_MESSAGE,
)
from notice import NOTICE_VARIABLE, Notice
from session_record import SessionRecord

HOOK_NAME = "agent-harness"
SCRIPTS = Path(__file__).resolve().parent


def git_version() -> tuple[int, int]:
    command = ["git", "version"]
    output = subprocess.run(command, check=True, capture_output=True, text=True).stdout
    major, minor = output.split()[2].split(".")[:2]
    return int(major), int(minor)


def scanner_problem() -> str | None:
    if not shutil.which(SCANNER):
        return MISSING_SCANNER_MESSAGE
    command = [SCANNER, "version"]
    output = subprocess.run(command, capture_output=True, text=True, check=False).stdout
    major = output.strip().removeprefix("v").split(".")[0]
    return OLD_SCANNER_MESSAGE if major.isdigit() and int(major) < MINIMUM_SCANNER else None


def hook_settings(record_path: Path) -> dict[str, str]:
    command = shlex.join([sys.executable, str(SCRIPTS / "pre_push.py"), str(record_path)])
    return {
        f"hook.{HOOK_NAME}.command": command,
        f"hook.{HOOK_NAME}.event": "pre-push",
        # These outrank the repository's and user's config, which could turn the hook off.
        f"hook.{HOOK_NAME}.enabled": "true",
        "hook.pre-push.enabled": "true",
    }


def refuse_all_script(notice: Notice) -> str:
    """Shell that makes every version of git run a `pre-push` script that refuses the push."""
    # Git before 2.31 ignores `GIT_CONFIG_COUNT`, but every version reads this variable.
    setting = f"core.hooksPath={SCRIPTS / 'old_git'}".replace("'", "'\\''")
    quoted = shlex.quote(f"'{setting}'")
    existing = "${GIT_CONFIG_PARAMETERS:+$GIT_CONFIG_PARAMETERS }"
    return (
        f'export GIT_CONFIG_PARAMETERS="{existing}"{quoted}\n'
        f"export {NOTICE_VARIABLE}={shlex.quote(str(notice.path))}\n"
    )


def environment_script(settings: Mapping[str, str]) -> str:
    """Shell that adds settings after whatever git configuration the environment already has."""
    lines = ["agent_harness_index=${GIT_CONFIG_COUNT:-0}"]
    for key, value in settings.items():
        lines += [
            f'export "GIT_CONFIG_KEY_$agent_harness_index={key}"',
            f'export "GIT_CONFIG_VALUE_$agent_harness_index="{shlex.quote(value)}',
            "agent_harness_index=$((agent_harness_index + 1))",
        ]
    lines.append("export GIT_CONFIG_COUNT=$agent_harness_index")
    return "\n".join(lines) + "\n"


def session_start_output(message: str) -> dict[str, object]:
    # Not every Claude Code surface shows `systemMessage`, so Claude is asked to pass it on too.
    return {
        "systemMessage": message,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": f"Tell the user this now: {message}",
        },
    }


def main() -> None:
    session_id = HookPayload.read(sys.stdin).session_id
    record_path = SessionRecord.path_for(os.environ, session_id)
    notice = Notice.beside(record_path)
    # The record says the hook is set up, so an earlier one goes first and a new one comes last.
    record_path.unlink(missing_ok=True)
    notice.take()
    git_is_old = git_version() < MINIMUM_GIT
    with open(os.environ["CLAUDE_ENV_FILE"], "a") as file:
        if git_is_old:
            file.write(refuse_all_script(notice))
        else:
            file.write(environment_script(hook_settings(record_path)))
    SessionRecord.from_environ(session_id, os.environ).write(record_path)
    missing = [OLD_GIT_MESSAGE] if git_is_old else []
    if problem := scanner_problem():
        missing.append(problem)
    if missing:
        sys.stdout.write(json.dumps(session_start_output(" ".join(missing))))


if __name__ == "__main__":
    main()
