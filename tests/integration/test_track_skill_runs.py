import json

import pytest

import track_skill_runs
from review_policy import FINDINGS_REQUIREMENT, format_run_cap_notice


@pytest.mark.parametrize(
    "event_fields",
    [
        {
            "hook_event_name": "UserPromptExpansion",
            "command_name": "code-review",
            "command_args": "medium",
        },
        {
            "hook_event_name": "PostToolUse",
            "tool_input": {"skill": "code-review:code-review", "args": "high"},
        },
    ],
)
def test_adds_the_cap_to_the_context_of_the_event_that_ran_the_skill(
    run_count_tracker, session_id, event_fields, run_hook_script
):
    run_count_tracker.add_run("code-review")
    run_count_tracker.add_run("code-review")

    result = run_hook_script(track_skill_runs, {"session_id": session_id} | event_fields)

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": event_fields["hook_event_name"],
            "additionalContext": (
                f"{FINDINGS_REQUIREMENT} {format_run_cap_notice('code-review', 3)}"
            ),
        }
    }


@pytest.fixture
def slash_command_payload(session_id):
    return {"session_id": session_id, "hook_event_name": "UserPromptExpansion"}


def test_gives_only_the_findings_requirement_below_the_cap(
    plugin_data_directory, slash_command_payload, run_hook_script
):
    payload = slash_command_payload | {"command_name": "code-review", "command_args": "medium"}

    result = run_hook_script(track_skill_runs, payload)

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptExpansion",
            "additionalContext": FINDINGS_REQUIREMENT,
        }
    }


def test_does_not_count_a_skill_that_is_not_required(
    run_count_tracker, slash_command_payload, run_hook_script
):
    payload = slash_command_payload | {"command_name": "walk-through", "command_args": ""}

    result = run_hook_script(track_skill_runs, payload)

    assert (result.returncode, result.stdout) == (0, "")
    assert run_count_tracker.count_of("walk-through") == 0


def test_does_not_count_a_blocked_low_effort_review(
    run_count_tracker, slash_command_payload, run_hook_script
):
    payload = slash_command_payload | {"command_name": "code-review", "command_args": "low"}

    result = run_hook_script(track_skill_runs, payload)

    assert (result.returncode, result.stdout) == (0, "")
    assert run_count_tracker.count_of("code-review") == 0
