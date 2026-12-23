import sys
from pathlib import Path

from git_hook_registration import format_pre_push_hook_registration_commands
from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE

CHECK_REQUIRED_SKILLS_SCRIPT = Path(__file__).with_name("check_required_skills.py")
CHECK_OUTGOING_COMMITS_SCRIPT = Path(__file__).with_name("check_outgoing_commits.py")


def format_push_hook_registration_commands(plugin_data_directory: str) -> str:
    assignment_missing_from_git_hook_environment = (
        f"{PLUGIN_DATA_DIRECTORY_VARIABLE}={plugin_data_directory}"
    )
    return format_pre_push_hook_registration_commands(
        "check-required-skills",
        [
            "env",
            assignment_missing_from_git_hook_environment,
            sys.executable,
            str(CHECK_REQUIRED_SKILLS_SCRIPT),
        ],
    ) + format_pre_push_hook_registration_commands(
        "check-outgoing-commits", [sys.executable, str(CHECK_OUTGOING_COMMITS_SCRIPT)]
    )
