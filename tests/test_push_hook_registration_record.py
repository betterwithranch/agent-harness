from push_hook_registration_record import PushHookRegistrationRecord


def test_keeps_each_sessions_record_apart_in_the_plugin_data_directory(tmp_path):
    environ = {"CLAUDE_PLUGIN_DATA": str(tmp_path)}

    record = PushHookRegistrationRecord.for_session(environ, "a-session")

    assert record.path == tmp_path / "push-hook-registrations" / "a-session"
