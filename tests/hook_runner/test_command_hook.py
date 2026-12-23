from hook_runner import CommandHook


def test_run_gives_the_hook_the_payload_and_the_repository(tmp_path):
    CommandHook('cat > "$CLAUDE_PROJECT_DIR/payload"').run(tmp_path, '{"session_id": "s"}')

    assert (tmp_path / "payload").read_text() == '{"session_id": "s"}'
