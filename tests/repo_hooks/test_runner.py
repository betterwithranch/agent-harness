import json

from hook_settings import CommandHook, Rejected
from report import Report
from runner import run


def hook(text, timeout=5):
    return CommandHook("key", text, None, timeout)


def test_gives_the_hook_the_payload_with_the_repository_as_cwd(make_event, tmp_path):
    event = make_event(stop_hook_active=True)

    run(hook("cat > .payload"), event)

    assert json.loads((tmp_path / ".payload").read_text()) == {
        "hook_event_name": "Stop",
        "stop_hook_active": True,
        "cwd": str(tmp_path),
    }


def test_reports_a_hook_that_outlasts_its_timeout(make_event, tmp_path):
    report = run(hook("sleep 5", timeout=0.2), make_event())

    message = f"[{tmp_path.name}] Stop hook `sleep 5` timed out after 0 seconds."
    assert report == Report(messages=[message], failed=True)


def test_reports_a_hook_there_is_no_time_left_for(make_event, tmp_path):
    report = run(hook("true"), make_event(seconds_left=0))

    message = f"[{tmp_path.name}] Stop hook `true` was not run: no time left for this event."
    assert report == Report(messages=[message], failed=True)


def test_reports_a_command_that_cannot_start(make_event, tmp_path):
    report = run(hook("true\0"), make_event())

    message = f"[{tmp_path.name}] Stop hook `true\0` failed to start: embedded null byte"
    assert report == Report(messages=[message], failed=True)


def test_reports_a_rejected_hook_without_running_it(make_event, tmp_path):
    rejected = Rejected("key", "hook", "was not run: not an object.", failed=True)

    report = run(rejected, make_event())

    message = f"[{tmp_path.name}] Stop hook was not run: not an object."
    assert report == Report(messages=[message], failed=True)
