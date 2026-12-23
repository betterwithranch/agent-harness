import pytest

from hook_runner import CommandHook


@pytest.mark.parametrize(
    ("command", "reason"),
    [
        ("echo broken >&2; exit 2", "broken"),
        ("""echo '{"decision": "block", "reason": "fix it"}'""", "fix it"),
        ("""echo '{"systemMessage": "a warning"}'""", None),
        ("echo done", None),
        ("exit 1", None),
    ],
)
def test_run_says_why_the_agent_must_keep_working(tmp_path, command, reason):
    assert CommandHook(command).run_for_block_reason(tmp_path, "{}") == reason


def test_run_gives_the_hook_the_payload_and_the_repository(tmp_path):
    CommandHook('cat > "$CLAUDE_PROJECT_DIR/payload"').run_for_block_reason(
        tmp_path, '{"session_id": "s"}'
    )

    assert (tmp_path / "payload").read_text() == '{"session_id": "s"}'
