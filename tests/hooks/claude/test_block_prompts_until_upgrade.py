import json
import os
import subprocess

import pytest

from hooks.claude import block_prompts_until_upgrade


@pytest.fixture
def run_hook(module_command, create_fake_git):
    def run(version_output):
        return subprocess.run(
            module_command(block_prompts_until_upgrade),
            env={"PATH": f"{create_fake_git(version_output)}{os.pathsep}{os.environ['PATH']}"},
            capture_output=True,
            text=True,
            check=False,
        )

    return run


def test_an_older_git_blocks_a_prompt(run_hook):
    result = run_hook("git version 2.43.0")

    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert output["decision"] == "block"
    assert output["reason"].startswith("Upgrade required: ")


def test_a_supported_git_allows_a_prompt(run_hook):
    result = run_hook("git version 2.54.0")

    assert result.returncode == 0
    assert result.stdout == ""
