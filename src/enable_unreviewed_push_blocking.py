import os
import shlex
import sys
from pathlib import Path

from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE

BLOCK_UNREVIEWED_PUSH_SCRIPT = Path(__file__).with_name("block_unreviewed_push.py")


def compose_git_hook_command(script_path: Path) -> str:
    # git runs the hook from a shell command, which doesn't get the plugin's variables.
    plugin_data_directory = os.environ[PLUGIN_DATA_DIRECTORY_VARIABLE]
    assignment = f"{PLUGIN_DATA_DIRECTORY_VARIABLE}={plugin_data_directory}"
    return shlex.join(["env", assignment, sys.executable, str(script_path)])


def compose_git_config_exports(config_entries: dict[str, str]) -> str:
    # Numbered after the entries already there, which the environment may rely on.
    export_lines = []
    for key, value in config_entries.items():
        export_lines += [
            f'export "GIT_CONFIG_KEY_${{GIT_CONFIG_COUNT:-0}}="{shlex.quote(key)}',
            f'export "GIT_CONFIG_VALUE_${{GIT_CONFIG_COUNT:-0}}="{shlex.quote(value)}',
            "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        ]
    return "".join(f"{line}\n" for line in export_lines)


def main() -> None:
    config_entries = {
        "hook.block-unreviewed-push.event": "pre-push",
        "hook.block-unreviewed-push.command": compose_git_hook_command(
            BLOCK_UNREVIEWED_PUSH_SCRIPT
        ),
    }
    with open(os.environ["CLAUDE_ENV_FILE"], "a", encoding="utf-8") as env_file:
        env_file.write(compose_git_config_exports(config_entries))


if __name__ == "__main__":
    main()
