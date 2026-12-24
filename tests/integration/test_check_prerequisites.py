import json
import os

import pytest

import check_prerequisites
from minimum_git_version import format_git_upgrade_notice
from push_hook_registration_record import PushHookRegistrationRecord


@pytest.fixture
def tool_directory(tmp_path, monkeypatch):
    directory = tmp_path / "tools"
    directory.mkdir()
    monkeypatch.setenv("PATH", str(directory))
    return directory


@pytest.fixture
def installed_git_version(request, tool_directory):
    fake_git_path = tool_directory / "git"
    fake_git_path.write_text(f"#!/bin/sh\necho 'git version {request.param}'\n")
    fake_git_path.chmod(0o755)
    return request.param


@pytest.fixture
def installed_betterleaks(tool_directory):
    fake_betterleaks_path = tool_directory / "betterleaks"
    fake_betterleaks_path.touch()
    fake_betterleaks_path.chmod(0o755)


@pytest.fixture
def registered_push_hooks(plugin_data_directory, claude_process_id, session_id):
    PushHookRegistrationRecord.for_session(os.environ, session_id).save()


@pytest.fixture
def hook_input(plugin_data_directory, claude_process_id, session_id):
    return {"session_id": session_id}


@pytest.mark.parametrize("installed_git_version", ["2.56.1"], indirect=True)
def test_allows_a_prompt_when_every_prerequisite_is_met(
    installed_git_version, registered_push_hooks, hook_input, installed_betterleaks, run_hook_script
):
    result = run_hook_script(check_prerequisites, hook_input)

    assert (result.returncode, result.stdout) == (0, "")


@pytest.mark.parametrize("installed_git_version", ["2.43.0"], indirect=True)
def test_blocks_a_prompt_on_an_older_git(
    installed_git_version, registered_push_hooks, hook_input, installed_betterleaks, run_hook_script
):
    output = json.loads(run_hook_script(check_prerequisites, hook_input).stdout)

    assert output == {
        "decision": "block",
        "reason": format_git_upgrade_notice(f"git version {installed_git_version}\n"),
    }


@pytest.mark.parametrize("installed_git_version", ["2.56.1"], indirect=True)
def test_blocks_a_prompt_in_a_session_without_registered_push_hooks(
    installed_git_version, hook_input, installed_betterleaks, run_hook_script
):
    output = json.loads(run_hook_script(check_prerequisites, hook_input).stdout)

    assert output == {
        "decision": "block",
        "reason": check_prerequisites.UNREGISTERED_PUSH_HOOKS_NOTICE,
    }


@pytest.mark.parametrize("installed_git_version", ["2.56.1"], indirect=True)
def test_blocks_a_resumed_session_registered_only_by_an_earlier_process(
    installed_git_version,
    registered_push_hooks,
    hook_input,
    monkeypatch,
    installed_betterleaks,
    run_hook_script,
):
    monkeypatch.setenv("CLAUDE_PID", "5678")

    output = json.loads(run_hook_script(check_prerequisites, hook_input).stdout)

    assert output["reason"] == check_prerequisites.UNREGISTERED_PUSH_HOOKS_NOTICE


@pytest.mark.parametrize("installed_git_version", ["2.43.0"], indirect=True)
def test_names_every_missing_prerequisite_in_one_message(
    installed_git_version, hook_input, run_hook_script
):
    output = json.loads(run_hook_script(check_prerequisites, hook_input).stdout)

    assert output["reason"].split("\n") == [
        format_git_upgrade_notice(f"git version {installed_git_version}\n"),
        check_prerequisites.UNREGISTERED_PUSH_HOOKS_NOTICE,
        check_prerequisites.MISSING_BETTERLEAKS_NOTICE,
    ]


@pytest.mark.parametrize("installed_git_version", ["2.56.1"], indirect=True)
def test_blocks_a_prompt_without_betterleaks(
    installed_git_version, registered_push_hooks, hook_input, run_hook_script
):
    output = json.loads(run_hook_script(check_prerequisites, hook_input).stdout)

    assert output == {
        "decision": "block",
        "reason": check_prerequisites.MISSING_BETTERLEAKS_NOTICE,
    }
