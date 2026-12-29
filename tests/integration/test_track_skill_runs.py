import json
import subprocess

import pytest

import track_skill_runs
from review_policy import FINDINGS_REQUIREMENT


@pytest.mark.parametrize(
    "event_fields",
    [
        {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"},
        {"hook_event_name": "PostToolUse", "tool_input": {"skill": "code-review:code-review"}},
    ],
)
def test_adds_the_requirement_to_the_context_of_the_event_that_ran_the_skill(
    plugin_data_directory, session_id, event_fields, run_hook_script, tmp_path
):
    payload = {"session_id": session_id, "cwd": str(tmp_path)} | event_fields

    result = run_hook_script(track_skill_runs, payload)

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": event_fields["hook_event_name"],
            "additionalContext": f"{FINDINGS_REQUIREMENT} {track_skill_runs.NO_COMMIT_NOTICE}",
        }
    }


@pytest.fixture
def slash_command_payload(session_id, tmp_path):
    return {
        "session_id": session_id,
        "hook_event_name": "UserPromptExpansion",
        "cwd": str(tmp_path),
    }


def test_does_not_count_a_skill_that_is_not_required(
    skill_run_tracker, slash_command_payload, run_hook_script
):
    payload = slash_command_payload | {"command_name": "walk-through"}

    result = run_hook_script(track_skill_runs, payload)

    assert (result.returncode, result.stdout) == (0, "")
    assert skill_run_tracker.has_run("walk-through") is False


def test_records_the_commit_checked_out_in_the_working_directory(
    committed_repository,
    skill_run_tracker,
    slash_command_payload,
    run_hook_script,
):
    payload = slash_command_payload | {
        "command_name": "code-review",
        "cwd": str(committed_repository),
    }

    run_hook_script(track_skill_runs, payload)

    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=committed_repository,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert skill_run_tracker.commits_seen_by("code-review") == {head}
