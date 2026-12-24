import os

import pytest

import register_push_hook
from push_hook_registration_record import PushHookRegistrationRecord
from push_hooks import format_registrations


@pytest.fixture
def env_file_path(tmp_path, monkeypatch):
    path = tmp_path / "env.sh"
    monkeypatch.setenv("CLAUDE_ENV_FILE", str(path))
    return path


@pytest.fixture
def registration_record(plugin_data_directory, session_id):
    return PushHookRegistrationRecord.for_session(os.environ, session_id)


def test_keeps_what_the_env_file_already_has_when_registering_the_push_hook(
    env_file_path, plugin_data_directory, session_id, run_hook_script
):
    existing_content = "export SET_BY_ANOTHER_HOOK=1\n"
    env_file_path.write_text(existing_content)

    run_hook_script(register_push_hook, {"session_id": session_id}).check_returncode()

    registration_commands = format_registrations(str(plugin_data_directory))
    assert env_file_path.read_text() == existing_content + registration_commands


def test_records_the_session_whose_push_hooks_it_registered(
    env_file_path, registration_record, session_id, run_hook_script
):
    run_hook_script(register_push_hook, {"session_id": session_id}).check_returncode()

    assert registration_record.exists()


def test_leaves_no_record_when_registering_fails(
    env_file_path, registration_record, session_id, run_hook_script
):
    env_file_path.mkdir()
    registration_record.save()

    run_hook_script(register_push_hook, {"session_id": session_id})

    assert not registration_record.exists()
