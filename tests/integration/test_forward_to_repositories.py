import json

import pytest

import forward_to_repositories


@pytest.fixture(autouse=True)
def cloud_session(project_directory, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project_directory))


def test_gives_each_repository_hook_the_input(
    project_directory, create_repository, run_hook_script
):
    app = create_repository(project_directory / "app", Stop="cat > received")
    web = create_repository(project_directory / "web", Stop="cat > received")
    event = {"hook_event_name": "Stop", "session_id": "s"}

    run_hook_script(forward_to_repositories, event)

    assert [json.loads((repository / "received").read_text()) for repository in (app, web)] == [
        event,
        event,
    ]


def test_returns_the_answers_of_the_hooks_as_one(
    project_directory, create_repository, run_hook_script
):
    lint = "echo lint >&2; exit 2"
    types = """echo '{"decision": "block", "reason": "types", "systemMessage": "not reviewed"}'"""
    app = create_repository(project_directory / "app", Stop=lint)
    web = create_repository(project_directory / "web", Stop=types)

    result = run_hook_script(forward_to_repositories, {"hook_event_name": "Stop"})

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": f"[{app}] `{lint}`:\nlint\n\n[{web}] `{types}`:\ntypes",
        "systemMessage": f"[{web}] `{types}`:\nnot reviewed",
    }


def test_runs_only_the_hooks_of_the_edited_files_repository(
    project_directory, create_repository, run_hook_script
):
    app = create_repository(project_directory / "app", PostToolUse="echo app >&2; exit 2")
    create_repository(project_directory / "web", PostToolUse="echo web >&2; exit 2")

    result = run_hook_script(
        forward_to_repositories,
        {
            "hook_event_name": "PostToolUse",
            "tool_name": "Edit",
            "tool_input": {"file_path": str(app / "main.py")},
        },
    )

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": f"[{app}] `echo app >&2; exit 2`:\napp",
    }


def test_passes_session_start_output_to_the_agent_and_failures_to_the_user(
    project_directory, create_repository, run_hook_script
):
    app = create_repository(project_directory / "app", SessionStart="echo ready")
    web = create_repository(project_directory / "web", SessionStart="echo broken >&2; exit 2")

    result = run_hook_script(
        forward_to_repositories, {"hook_event_name": "SessionStart", "source": "startup"}
    )

    assert json.loads(result.stdout) == {
        "systemMessage": f"[{web}] `echo broken >&2; exit 2`:\nbroken",
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": f"[{app}] `echo ready`:\nready",
        },
    }


def test_exits_with_the_blocking_code_when_it_crashes(
    project_directory, create_repository, run_hook_script
):
    app = create_repository(project_directory / "app", Stop="true")
    (app / ".claude" / "settings.json").write_text("{")

    result = run_hook_script(forward_to_repositories, {"hook_event_name": "Stop"})

    assert result.returncode == 2
    assert "JSONDecodeError" in result.stderr


def test_runs_nothing_outside_a_cloud_session(
    project_directory, monkeypatch, create_repository, run_hook_script
):
    create_repository(project_directory / "app", Stop="echo lint >&2; exit 2")

    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "")

    result = run_hook_script(forward_to_repositories, {"hook_event_name": "Stop"})

    assert (result.returncode, result.stdout) == (0, "")
