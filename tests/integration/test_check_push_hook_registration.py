import json
import os

import check_push_hook_registration
from push_hook_registration_record import PushHookRegistrationRecord


def test_blocks_a_prompt_in_a_session_without_registered_push_hooks(
    plugin_data_directory, claude_process_id, session_id, run_hook_script
):
    result = run_hook_script(check_push_hook_registration, {"session_id": session_id})

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": check_push_hook_registration.UNREGISTERED_PUSH_HOOKS_NOTICE,
    }


def test_allows_a_prompt_in_a_session_with_registered_push_hooks(
    plugin_data_directory, claude_process_id, session_id, run_hook_script
):
    PushHookRegistrationRecord.for_session(os.environ, session_id).save()

    result = run_hook_script(check_push_hook_registration, {"session_id": session_id})

    assert (result.returncode, result.stdout) == (0, "")


def test_blocks_a_resumed_session_registered_only_by_an_earlier_process(
    plugin_data_directory, claude_process_id, session_id, monkeypatch, run_hook_script
):
    PushHookRegistrationRecord.for_session(os.environ, session_id).save()
    monkeypatch.setenv("CLAUDE_PID", "5678")

    result = run_hook_script(check_push_hook_registration, {"session_id": session_id})

    assert json.loads(result.stdout)["decision"] == "block"
