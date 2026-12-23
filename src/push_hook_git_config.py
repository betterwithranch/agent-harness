import shlex
import sys
from pathlib import Path

from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE

CHECK_REQUIRED_SKILLS_SCRIPT = Path(__file__).with_name("check_required_skills.py")
CHECK_FOR_PERSONAL_DETAILS_SCRIPT = Path(__file__).with_name("check_for_personal_details.py")


def _compose_git_config_append(key: str, quoted_value: str) -> str:
    return (
        f'export "GIT_CONFIG_KEY_${{GIT_CONFIG_COUNT:-0}}="{key}\n'
        f'export "GIT_CONFIG_VALUE_${{GIT_CONFIG_COUNT:-0}}="{quoted_value}\n'
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))\n"
    )


def _compose_pre_push_hook(name: str, command: list[str]) -> str:
    # Numbered after the entries already there, which the environment may rely on.
    return _compose_git_config_append(
        f"hook.{name}.event", "pre-push"
    ) + _compose_git_config_append(f"hook.{name}.command", shlex.quote(shlex.join(command)))


def compose_push_hook_registration(plugin_data_directory: str) -> str:
    # git runs the hook from a shell command, which doesn't get the plugin's variables.
    data_directory_assignment = f"{PLUGIN_DATA_DIRECTORY_VARIABLE}={plugin_data_directory}"
    return _compose_pre_push_hook(
        "check-required-skills",
        ["env", data_directory_assignment, sys.executable, str(CHECK_REQUIRED_SKILLS_SCRIPT)],
    ) + _compose_pre_push_hook(
        "check-for-personal-details", [sys.executable, str(CHECK_FOR_PERSONAL_DETAILS_SCRIPT)]
    )
