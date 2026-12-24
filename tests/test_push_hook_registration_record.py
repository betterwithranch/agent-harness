from push_hook_registration_record import PushHookRegistrationRecord


def test_keeps_a_record_per_session_and_claude_process_in_the_plugin_data_directory(tmp_path):
    environ = {"CLAUDE_PLUGIN_DATA": str(tmp_path), "CLAUDE_PID": "1234"}

    record = PushHookRegistrationRecord.for_session(environ, "a-session")

    assert record.path == tmp_path / "push-hook-registrations" / "a-session-1234"
