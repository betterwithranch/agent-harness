from target_repository.hook import Hook
from target_repository.repository import Repository


def test_run_gives_the_hook_its_stdin_and_the_repository(tmp_path):
    Hook('cat > "$CLAUDE_PROJECT_DIR/received"').run(Repository(tmp_path), "input")

    assert (tmp_path / "received").read_text() == "input"
