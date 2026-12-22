import os
import shlex
import sys
from collections.abc import Mapping
from pathlib import Path

from git_command import git
from hook_payload import HookPayload
from session_record import SessionRecord

HOOK_NAME = "agent-harness"
# The first version that runs a hook named in configuration. Older ones ignore it silently.
MINIMUM_GIT = (2, 54)
SCRIPTS = Path(__file__).resolve().parent


def git_version() -> tuple[int, int]:
    major, minor = git("version").decode().split()[2].split(".")[:2]
    return int(major), int(minor)


def git_settings(record_path: Path) -> dict[str, str]:
    if git_version() < MINIMUM_GIT:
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


def main() -> None:
    session_id = HookPayload.read(sys.stdin).session_id
    record_path = SessionRecord.path_for(os.environ, session_id)
    # The record says the hook is set up, so an earlier one goes first and a new one comes last.
    record_path.unlink(missing_ok=True)
    with open(os.environ["CLAUDE_ENV_FILE"], "a") as file:
        file.write(environment_script(git_settings(record_path)))
    SessionRecord.from_environ(session_id, os.environ).write(record_path)


if __name__ == "__main__":
    main()
