import json
import subprocess

import pytest

import track_skill_runs
from review_policy import FINDINGS_REQUIREMENT


@pytest.fixture
def not_a_repository_notice(tmp_path):
    error = subprocess.run(
        ["git", "rev-parse"], cwd=tmp_path, capture_output=True, text=True, check=False
    ).stderr
    return track_skill_runs.format_no_snapshot_notice(error)


@pytest.mark.parametrize(
    "event_fields",
    [
        {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"},
        {"hook_event_name": "PostToolUse", "tool_input": {"skill": "code-review:code-review"}},
    ],
)
def test_adds_the_requirement_to_the_context_of_the_event_that_ran_the_skill(
    plugin_data_directory,
    session_id,
    event_fields,
    run_hook_script,
    tmp_path,
    not_a_repository_notice,
):
    payload = {"session_id": session_id, "cwd": str(tmp_path)} | event_fields

    result = run_hook_script(track_skill_runs, payload)

    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": event_fields["hook_event_name"],
            "additionalContext": f"{FINDINGS_REQUIREMENT} {not_a_repository_notice}",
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
    assert skill_run_tracker.coverage_of("walk-through") == []


def test_records_the_tree_of_the_uncommitted_files_without_staging_them(
    committed_repository,
    skill_run_tracker,
    slash_command_payload,
    run_hook_script,
    run_git_in_repository,
):
    (committed_repository / "a-file").write_text("a-change")
    payload = slash_command_payload | {
        "command_name": "code-review",
        "cwd": str(committed_repository),
    }

    run_hook_script(track_skill_runs, payload)

    status = run_git_in_repository("status", "--porcelain")
    run_git_in_repository("add", "--all")
    staged_tree = run_git_in_repository("write-tree")
    assert (status, skill_run_tracker.coverage_of("code-review")) == (
        "?? a-file",
        [staged_tree],
    )


def test_records_the_pushed_commit_the_work_starts_from_for_a_once_per_push_skill(
    committed_repository,
    head_commit,
    skill_run_tracker,
    slash_command_payload,
    run_hook_script,
    run_git_in_repository,
):
    run_git_in_repository("update-ref", "refs/remotes/origin/main", head_commit)
    run_git_in_repository("commit", "--allow-empty", "--message=unpushed")
    payload = slash_command_payload | {
        "command_name": "simplify",
        "cwd": str(committed_repository),
    }

    run_hook_script(track_skill_runs, payload)

    assert skill_run_tracker.coverage_of("simplify") == [head_commit]


def test_a_once_per_push_skill_run_with_no_new_work_covers_nothing(
    committed_repository,
    head_commit,
    skill_run_tracker,
    slash_command_payload,
    run_hook_script,
    run_git_in_repository,
):
    run_git_in_repository("update-ref", "refs/remotes/origin/main", head_commit)
    payload = slash_command_payload | {
        "command_name": "simplify",
        "cwd": str(committed_repository),
    }

    run_hook_script(track_skill_runs, payload)

    assert skill_run_tracker.coverage_of("simplify") == [""]
