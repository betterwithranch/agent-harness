from target_repository import Hook, Repository


def test_run_gives_the_hook_the_payload_and_the_repository(tmp_path):
    Hook('cat > "$CLAUDE_PROJECT_DIR/payload"').run(Repository(tmp_path), '{"session_id": "s"}')

    assert (tmp_path / "payload").read_text() == '{"session_id": "s"}'
