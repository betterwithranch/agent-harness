import json
import subprocess

import pytest

import track_skill_runs
from review_policy import FINDINGS_REQUIREMENT, format_run_cap_notice


@pytest.mark.parametrize(
    "event_fields",
    [
        {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"},
        {"hook_event_name": "PostToolUse", "tool_input": {"skill": "code-review:code-review"}},
    ],
)
def test_adds_the_cap_to_the_context_of_the_event_that_ran_the_skill(
    skill_run_tracker, session_id, event_fields, run_hook_script, tmp_path
):
    skill_run_tracker.add_run("code-review", [])
    skill_run_tracker.add_run("code-review", [])

    payload = {"session_id": session_id, "cwd": str(tmp_path)} | event_fields

    result = run_hook_script(track_skill_runs, payload)

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": event_fields["hook_event_name"],
            "additionalContext": (
                f"{FINDINGS_REQUIREMENT} {track_skill_runs.NO_COMMIT_NOTICE} "
                f"{format_run_cap_notice('code-review', 3)}"
            ),
        }
    }


@pytest.fixture
def slash_command_payload(session_id, tmp_path):
    return {
        "session_id": session_id,
        "hook_event_name": "UserPromptExpansion",
        "cwd": str(tmp_path),
    }


def test_gives_only_the_findings_requirement_below_the_cap(
    plugin_data_directory, slash_command_payload, run_hook_script
):
    payload = slash_command_payload | {"command_name": "code-review"}

    result = run_hook_script(track_skill_runs, payload)

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptExpansion",
            "additionalContext": f"{FINDINGS_REQUIREMENT} {track_skill_runs.NO_COMMIT_NOTICE}",
        }
    }


def test_does_not_count_a_skill_that_is_not_required(
    skill_run_tracker, slash_command_payload, run_hook_script
):
    payload = slash_command_payload | {"command_name": "walk-through"}

    result = run_hook_script(track_skill_runs, payload)

    assert (result.returncode, result.stdout) == (0, "")
    assert skill_run_tracker.count_of("walk-through") == 0


@pytest.fixture
def committed_repository(tmp_path):
    repository = tmp_path / "repository"
    identity = ["-c", "user.name=a-name", "-c", "user.email=a-name@example.com"]
    subprocess.run(["git", "init", "--quiet", repository], check=True)
    subprocess.run(
        ["git", *identity, "commit", "--quiet", "--allow-empty", "--message=a-commit"],
        cwd=repository,
        check=True,
    )
    return repository


@pytest.mark.parametrize("directory_name", ["repository", "."])
def test_records_the_commit_checked_out_in_or_directly_inside_the_working_directory(
    directory_name,
    committed_repository,
    skill_run_tracker,
    slash_command_payload,
    run_hook_script,
    tmp_path,
):
    payload = slash_command_payload | {
        "command_name": "code-review",
        "cwd": str(tmp_path / directory_name),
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
