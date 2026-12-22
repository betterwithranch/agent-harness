import json
import os
import shlex
import shutil
import sys
from collections.abc import Mapping
from pathlib import Path

from betterleaks import SCANNER
from git_command import git
from hook_payload import HookPayload
from notice import Notice
from session_record import SessionRecord
from shortfall import MINIMUM_GIT, NO_SCANNER, OLD_GIT, Shortfall

HOOK_NAME = "agent-harness"
SCRIPTS = Path(__file__).resolve().parent


def git_version() -> tuple[int, int]:
    major, minor = git("version").decode().split()[2].split(".")[:2]
    return int(major), int(minor)


def shortfalls() -> list[Shortfall]:
    found = [OLD_GIT] if git_version() < MINIMUM_GIT else []
    return found if shutil.which(SCANNER) else [*found, NO_SCANNER]


def git_settings(record_path: Path, missing: list[Shortfall]) -> dict[str, str]:
    if OLD_GIT in missing:
        # The one hook setting an old git obeys: every push runs a script that refuses it.
        return {"core.hooksPath": str(SCRIPTS / "old_git")}
    command = shlex.join([sys.executable, str(SCRIPTS / "pre_push.py"), str(record_path)])
    return {
        f"hook.{HOOK_NAME}.command": command,
        f"hook.{HOOK_NAME}.event": "pre-push",
        # These outrank the repository's and user's config, which could turn the hook off.
        f"hook.{HOOK_NAME}.enabled": "true",
        "hook.pre-push.enabled": "true",
    }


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


def session_start_output(missing: list[Shortfall]) -> dict[str, object]:
    text = " ".join(shortfall.message for shortfall in missing)
    # Not every Claude Code surface shows `systemMessage`, so Claude is asked to pass it on too.
    return {
        "systemMessage": text,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": f"Tell the user this now: {text}",
        },
    }


def main() -> None:
    session_id = HookPayload.read(sys.stdin).session_id
    record_path = SessionRecord.path_for(os.environ, session_id)
    # The record says the hook is set up, so an earlier one goes first and a new one comes last.
    record_path.unlink(missing_ok=True)
    missing = shortfalls()
    notice = shlex.quote(str(Notice.beside(record_path).path))
    with open(os.environ["CLAUDE_ENV_FILE"], "a") as file:
        file.write(environment_script(git_settings(record_path, missing)))
        file.write(f"export AGENT_HARNESS_NOTICE={notice}\n")
    SessionRecord.from_environ(session_id, os.environ).write(record_path)
    if missing:
        sys.stdout.write(json.dumps(session_start_output(missing)))


if __name__ == "__main__":
    main()
