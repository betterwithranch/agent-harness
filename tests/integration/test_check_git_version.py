import json
import os

import pytest

import check_git_version
from minimum_git_version import format_git_upgrade_notice


@pytest.fixture
def run_check_with_git_version(tmp_path, monkeypatch, run_hook_script):
    def run(git_version):
        fake_git_path = tmp_path / "git"
        fake_git_path.write_text(f"#!/bin/sh\necho 'git version {git_version}'\n")
        fake_git_path.chmod(0o755)
        monkeypatch.setenv("PATH", str(tmp_path), prepend=os.pathsep)
        return run_hook_script(check_git_version, {})

    return run


def test_blocks_a_prompt_on_an_older_git(run_check_with_git_version):
    output = json.loads(run_check_with_git_version("2.43.0").stdout)

    assert output == {
        "decision": "block",
        "reason": format_git_upgrade_notice("git version 2.43.0\n"),
    }


def test_allows_a_prompt_on_a_new_enough_git(run_check_with_git_version):
    result = run_check_with_git_version("2.56.1")

    assert (result.returncode, result.stdout) == (0, "")
