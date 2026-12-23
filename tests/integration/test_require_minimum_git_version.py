import json
import os

import pytest
from hook_process import HookProcess

import require_minimum_git_version


@pytest.fixture
def submit_prompt(tmp_path):
    def submit(git_version):
        fake_git_path = tmp_path / "git"
        fake_git_path.write_text(f"#!/bin/sh\necho 'git version {git_version}'\n")
        fake_git_path.chmod(0o755)
        environ = {"PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
        return HookProcess(require_minimum_git_version, environ).run({})

    return submit


def test_blocks_a_prompt_on_an_older_git(submit_prompt):
    output = json.loads(submit_prompt("2.43.0").stdout)

    assert output["decision"] == "block"
    assert output["reason"].startswith("Upgrade required: ")


def test_allows_a_prompt_on_a_new_enough_git(submit_prompt):
    result = submit_prompt("2.56.1")

    assert (result.returncode, result.stdout) == (0, "")
