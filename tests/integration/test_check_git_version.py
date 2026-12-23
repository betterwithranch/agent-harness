import json
import os

import pytest

import check_git_version
from minimum_git_version import format_git_upgrade_notice


@pytest.fixture
def installed_git_version(request, tmp_path, monkeypatch):
    fake_git_path = tmp_path / "git"
    fake_git_path.write_text(f"#!/bin/sh\necho 'git version {request.param}'\n")
    fake_git_path.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path), prepend=os.pathsep)
    return request.param


@pytest.mark.parametrize("installed_git_version", ["2.43.0"], indirect=True)
def test_blocks_a_prompt_on_an_older_git(installed_git_version, run_hook_script):
    output = json.loads(run_hook_script(check_git_version, {}).stdout)

    assert output == {
        "decision": "block",
        "reason": format_git_upgrade_notice(f"git version {installed_git_version}\n"),
    }


@pytest.mark.parametrize("installed_git_version", ["2.56.1"], indirect=True)
def test_allows_a_prompt_on_a_new_enough_git(installed_git_version, run_hook_script):
    result = run_hook_script(check_git_version, {})

    assert (result.returncode, result.stdout) == (0, "")
