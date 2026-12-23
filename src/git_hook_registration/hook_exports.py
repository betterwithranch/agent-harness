import shlex
import sys
from pathlib import Path

from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE

BLOCK_UNREVIEWED_PUSH_SCRIPT = Path(__file__).parents[1] / "block_unreviewed_push.py"


def _compose_git_config_export(key: str, shell_value: str) -> str:
    return (
        f'export "GIT_CONFIG_KEY_${{GIT_CONFIG_COUNT:-0}}="{key}\n'
        f'export "GIT_CONFIG_VALUE_${{GIT_CONFIG_COUNT:-0}}="{shell_value}\n'
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))\n"
    )


def compose_push_hook_exports(plugin_data_directory: str) -> str:
    # git runs the hook from a shell command, which doesn't get the plugin's variables.
    assignment = f"{PLUGIN_DATA_DIRECTORY_VARIABLE}={plugin_data_directory}"
    command = shlex.join(["env", assignment, sys.executable, str(BLOCK_UNREVIEWED_PUSH_SCRIPT)])
    # Numbered after the entries already there, which the environment may rely on.
    return _compose_git_config_export(
        "hook.block-unreviewed-push.event", "pre-push"
    ) + _compose_git_config_export("hook.block-unreviewed-push.command", shlex.quote(command))
