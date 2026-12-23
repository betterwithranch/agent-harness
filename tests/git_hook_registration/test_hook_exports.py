import os
import shlex
import subprocess
import sys
from pathlib import Path

from git_hook_registration.hook_exports import compose_push_hook_exports

SOURCE_DIRECTORY = Path(__file__).parents[2] / "src"


def test_the_exports_add_the_push_hook_after_the_git_config_entries_already_there():
    exports = compose_push_hook_exports("/a data directory")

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

    command = shlex.join(
        [
            "env",
            "CLAUDE_PLUGIN_DATA=/a data directory",
            sys.executable,
            str(SOURCE_DIRECTORY / "block_unreviewed_push.py"),
        ]
    )
    assert {line for line in result.stdout.splitlines() if line.startswith("GIT_CONFIG_")} == {
        "GIT_CONFIG_COUNT=3",
        "GIT_CONFIG_KEY_0=example.key",
        "GIT_CONFIG_VALUE_0=kept",
        "GIT_CONFIG_KEY_1=hook.block-unreviewed-push.event",
        "GIT_CONFIG_VALUE_1=pre-push",
        "GIT_CONFIG_KEY_2=hook.block-unreviewed-push.command",
        f"GIT_CONFIG_VALUE_2={command}",
    }
