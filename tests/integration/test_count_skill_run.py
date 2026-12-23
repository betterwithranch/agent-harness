import json

import pytest
from hook_process import HookProcess

import count_skill_run
from review_gate import RunCountsFile, RunCountTracker, compose_run_cap_notice


@pytest.mark.parametrize(
    "event_fields",
    [
        {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"},
        {"hook_event_name": "PostToolUse", "tool_input": {"skill": "code-review:code-review"}},
    ],
)
def test_reports_the_cap_to_the_event_that_ran_the_skill(plugin_environ, event_fields):
    RunCountsFile.for_session(plugin_environ, "a-session").write(
        RunCountTracker({"code-review": 2})
    )

    result = HookProcess(count_skill_run, plugin_environ).run(
        {"session_id": "a-session"} | event_fields
    )

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": event_fields["hook_event_name"],
            "additionalContext": compose_run_cap_notice("code-review", 3),
        }
    }


@pytest.mark.parametrize(
    ("skill", "counts"),
    [("code-review", RunCountTracker({"code-review": 1})), ("simplify", RunCountTracker())],
)
def test_says_nothing_below_the_cap_and_counts_only_required_skills(plugin_environ, skill, counts):
    payload = {
        "session_id": "a-session",
        "hook_event_name": "UserPromptExpansion",
        "command_name": skill,
    }

    result = HookProcess(count_skill_run, plugin_environ).run(payload)

    assert (result.returncode, result.stdout) == (0, "")
    assert RunCountsFile.for_session(plugin_environ, "a-session").read() == counts
