from session_record import SessionRecord


def test_carries_what_the_git_hook_needs_and_nothing_else(tmp_path):
    carried = {
        "CLAUDE_PLUGIN_DATA": str(tmp_path),
        "CLAUDE_PLUGIN_OPTION_MAX_RUNS": "5",
    }
    path = SessionRecord.path_for(carried, "s")

    private = {"CLAUDE_CODE_USER_EMAIL": "someone@example.invalid", "HOME": "/root"}

    SessionRecord.from_environ("s", carried | private).write(path)

    assert SessionRecord.read(path) == SessionRecord("s", carried)


def test_only_the_owner_can_read_it(tmp_path):
    path = tmp_path / "records" / "s.json"

    SessionRecord("s", {}).write(path)

    assert path.stat().st_mode & 0o777 == 0o600
