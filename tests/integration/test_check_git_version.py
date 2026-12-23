import json
import os

import check_git_version
from minimum_git_version import format_git_upgrade_notice


def set_git_version(git_version, git_directory, monkeypatch):
    fake_git_path = git_directory / "git"
    fake_git_path.write_text(f"#!/bin/sh\necho 'git version {git_version}'\n")
    fake_git_path.chmod(0o755)
    monkeypatch.setenv("PATH", str(git_directory), prepend=os.pathsep)


def test_blocks_a_prompt_on_an_older_git(tmp_path, monkeypatch, run_hook_script):
    set_git_version("2.43.0", tmp_path, monkeypatch)

    output = json.loads(run_hook_script(check_git_version, {}).stdout)

    assert output == {
        "decision": "block",
        "reason": format_git_upgrade_notice("git version 2.43.0\n"),
    }


def test_allows_a_prompt_on_a_new_enough_git(tmp_path, monkeypatch, run_hook_script):
    set_git_version("2.56.1", tmp_path, monkeypatch)

    result = run_hook_script(check_git_version, {})

    assert (result.returncode, result.stdout) == (0, "")
