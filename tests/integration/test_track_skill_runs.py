import json

import pytest
from hook_process import HookProcess

import track_skill_runs
from review_policy import compose_run_cap_notice
from skill_run_tracking import RunCountTracker


@pytest.mark.parametrize(
    "event_fields",
    [
        {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"},
        {"hook_event_name": "PostToolUse", "tool_input": {"skill": "code-review:code-review"}},
    ],
)
def test_reports_the_cap_to_the_event_that_ran_the_skill(plugin_environ, event_fields):
    run_count_tracker = RunCountTracker.for_session(plugin_environ, "a-session")
    run_count_tracker.add_run("code-review")
    run_count_tracker.add_run("code-review")

    result = HookProcess(track_skill_runs, plugin_environ).run(
        {"session_id": "a-session"} | event_fields
    )

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": event_fields["hook_event_name"],
            "additionalContext": compose_run_cap_notice("code-review", 3),
        }
    }


@pytest.fixture
def slash_command_payload():
    return {"session_id": "a-session", "hook_event_name": "UserPromptExpansion"}


def test_says_nothing_below_the_cap(plugin_environ, slash_command_payload):
    payload = slash_command_payload | {"command_name": "code-review"}

    result = HookProcess(track_skill_runs, plugin_environ).run(payload)

    assert (result.returncode, result.stdout) == (0, "")
    assert RunCountTracker.for_session(plugin_environ, "a-session").add_run("code-review") == 2


def test_does_not_count_a_skill_that_is_not_required(plugin_environ, slash_command_payload):
    payload = slash_command_payload | {"command_name": "walk-through"}

    result = HookProcess(track_skill_runs, plugin_environ).run(payload)

    assert (result.returncode, result.stdout) == (0, "")
    assert RunCountTracker.for_session(plugin_environ, "a-session").add_run("walk-through") == 1
