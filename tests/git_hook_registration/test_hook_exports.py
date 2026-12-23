import os
import shlex
import subprocess
import sys
from pathlib import Path

from git_hook_registration import compose_git_hook_command, compose_git_hook_exports


def test_the_hook_command_runs_the_script_with_the_variables():
    command = compose_git_hook_command(Path("a dir/hook.py"), {"NAME": "a value"})

    assert shlex.split(command) == ["env", "NAME=a value", sys.executable, "a dir/hook.py"]


def test_the_exports_add_the_hook_after_the_git_config_entries_already_there():
    exports = compose_git_hook_exports("a-hook", "pre-push", "run 'the hook'")

    result = subprocess.run(
        ["bash", "-c", f"{exports}env"],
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

    assert {line for line in result.stdout.splitlines() if line.startswith("GIT_CONFIG_")} == {
        "GIT_CONFIG_COUNT=3",
        "GIT_CONFIG_KEY_0=example.key",
        "GIT_CONFIG_VALUE_0=kept",
        "GIT_CONFIG_KEY_1=hook.a-hook.event",
        "GIT_CONFIG_VALUE_1=pre-push",
        "GIT_CONFIG_KEY_2=hook.a-hook.command",
        "GIT_CONFIG_VALUE_2=run 'the hook'",
    }
