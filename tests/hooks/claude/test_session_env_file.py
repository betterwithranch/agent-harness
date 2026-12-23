import os
import subprocess

import pytest

from hooks.claude.session_env_file import SessionEnvFile


@pytest.fixture
def environ_with_a_setting(tmp_path):
    return {
        "PATH": os.environ["PATH"],
        "CLAUDE_ENV_FILE": str(tmp_path / "env.sh"),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "a.first",
        "GIT_CONFIG_VALUE_0": "kept",
    }


def test_adds_settings_after_the_existing_ones(environ_with_a_setting):
    SessionEnvFile(environ_with_a_setting).add_git_settings({"a.second": "2", "a.third": "3"})
    command = (
        '. "$CLAUDE_ENV_FILE"; git config a.first && git config a.second && git config a.third'
    )

    result = subprocess.run(
        ["bash", "-c", command],
        env=environ_with_a_setting,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.stdout == "kept\n2\n3\n"


def test_git_receives_a_value_the_shell_would_expand(environ_with_a_setting):
    SessionEnvFile(environ_with_a_setting).add_git_settings({"a.second": "it's $HOME"})

    result = subprocess.run(
        ["bash", "-c", '. "$CLAUDE_ENV_FILE"; git config a.second'],
        env=environ_with_a_setting,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.stdout == "it's $HOME\n"
