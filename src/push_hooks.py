import sys
from pathlib import Path

from git_hook_registration import format_pre_push_registration
from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE

CHECK_REQUIRED_SKILLS_SCRIPT = Path(__file__).with_name("check_required_skills.py")
CHECK_OUTGOING_COMMITS_SCRIPT = Path(__file__).with_name("check_outgoing_commits.py")


def _command_with_plugin_data_directory(script: Path, plugin_data_directory: str) -> list[str]:
    data_directory_assignment = f"{PLUGIN_DATA_DIRECTORY_VARIABLE}={plugin_data_directory}"
    return ["env", data_directory_assignment, sys.executable, str(script)]


def format_registrations(plugin_data_directory: str) -> str:
    return format_pre_push_registration(
        "check-required-skills",
        _command_with_plugin_data_directory(CHECK_REQUIRED_SKILLS_SCRIPT, plugin_data_directory),
    ) + format_pre_push_registration(
        "check-outgoing-commits", [sys.executable, str(CHECK_OUTGOING_COMMITS_SCRIPT)]
    )
