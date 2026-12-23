import os
import shlex
import subprocess
import sys
from pathlib import Path

from git_hook_setup.push_hook_registration import compose_push_hook_registration

SOURCE_DIRECTORY = Path(__file__).parents[2] / "src"


def test_registration_adds_the_push_hook_after_existing_git_config_entries():
    registration_commands = compose_push_hook_registration("/a data directory")

    listed_environment = subprocess.run(
        ["bash", "-c", f"{registration_commands}env"],
        env={
            "PATH": os.environ["PATH"],
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "example.key",
            "GIT_CONFIG_VALUE_0": "kept",
        },
        capture_output=True,
        text=True,
        check=True,
    )

    hook_command = shlex.join(
        [
            "env",
            "CLAUDE_PLUGIN_DATA=/a data directory",
            sys.executable,
            str(SOURCE_DIRECTORY / "check_required_skills.py"),
        ]
    )
    assert {
        line for line in listed_environment.stdout.splitlines() if line.startswith("GIT_CONFIG_")
    } == {
        "GIT_CONFIG_COUNT=3",
        "GIT_CONFIG_KEY_0=example.key",
        "GIT_CONFIG_VALUE_0=kept",
        "GIT_CONFIG_KEY_1=hook.check-required-skills.event",
        "GIT_CONFIG_VALUE_1=pre-push",
        "GIT_CONFIG_KEY_2=hook.check-required-skills.command",
        f"GIT_CONFIG_VALUE_2={hook_command}",
    }
