import json
import time

import pytest

from repo_hooks import CommandHook, HookOutcome


@pytest.fixture
def deadline():
    return time.monotonic() + 60


def test_run_gives_the_hook_the_payload_and_the_repository(tmp_path, deadline):
    hook = CommandHook('cat > "$CLAUDE_PROJECT_DIR/payload"')

    outcome = hook.run("h", tmp_path, {"session_id": "s"}, deadline)

    assert outcome == HookOutcome()
    assert json.loads((tmp_path / "payload").read_text()) == {"session_id": "s"}


@pytest.mark.parametrize("background", ["sleep 20 &", "setsid sleep 20 &"])
def test_a_background_process_does_not_delay_the_result(tmp_path, deadline, background):
    hook = CommandHook(f"{background} true", timeout=5)

    assert hook.run("h", tmp_path, {}, deadline) == HookOutcome()


def test_a_background_process_holding_stdin_does_not_stall_a_large_payload(tmp_path, deadline):
    hook = CommandHook("exec 3<&0; sleep 20 <&3 >/dev/null 2>&1 &", timeout=5)

    assert hook.run("h", tmp_path, {"last": "x" * 1_000_000}, deadline) == HookOutcome()


def test_run_blocks_on_output_that_is_not_utf8(tmp_path, deadline):
    command = "printf '\\377' >&2; exit 2"

    outcome = CommandHook(command).run("h", tmp_path, {}, deadline)

    assert outcome == HookOutcome(f"h `{command}`:\n\ufffd", succeeded=False)


def test_run_reports_a_hook_that_outlasts_its_timeout(tmp_path, deadline):
    hook = CommandHook("sleep 30 & sleep 30", timeout=0.2)

    assert hook.run("h", tmp_path, {}, deadline) == HookOutcome.failure(
        "h `sleep 30 & sleep 30` timed out after 0.2 seconds."
    )


def test_run_reports_a_hook_there_is_no_time_left_for(tmp_path):
    outcome = CommandHook("true").run("h", tmp_path, {}, time.monotonic())

    assert outcome == HookOutcome.failure("h `true` was not run: no time left.")


def test_run_reports_a_command_that_cannot_start(tmp_path, deadline):
    outcome = CommandHook("true\0").run("h", tmp_path, {}, deadline)

    assert outcome == HookOutcome.failure("h `true\0` failed to start: embedded null byte")
