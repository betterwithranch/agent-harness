import os
import subprocess
import sys

from push_hook_git_config import compose_push_hook_registration


def test_registration_adds_the_push_hook_after_existing_git_config_entries(
    monkeypatch, pytestconfig
):
    monkeypatch.setattr(sys, "executable", "/a/python3")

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
    assert {
        line for line in listed_environment.stdout.splitlines() if line.startswith("GIT_CONFIG_")
    } == {
        "GIT_CONFIG_COUNT=3",
        "GIT_CONFIG_KEY_0=example.key",
        "GIT_CONFIG_VALUE_0=kept",
        "GIT_CONFIG_KEY_1=hook.check-required-skills.event",
        "GIT_CONFIG_VALUE_1=pre-push",
        "GIT_CONFIG_KEY_2=hook.check-required-skills.command",
        (
            "GIT_CONFIG_VALUE_2=env 'CLAUDE_PLUGIN_DATA=/a data directory' /a/python3 "
            f"{pytestconfig.rootpath}/src/check_required_skills.py"
        ),
    }
