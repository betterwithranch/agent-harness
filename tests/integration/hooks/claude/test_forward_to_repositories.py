import json

import pytest
from create_repository import create_repository
from hook_process import HookProcess

from hooks.claude import forward_to_repositories


@pytest.fixture
def cloud_session_environ(project_directory):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(project_directory)}


def test_gives_each_hook_the_input_and_returns_their_answers_as_one(
    project_directory, cloud_session_environ
):
    lint = "cat > received; echo lint >&2; exit 2"
    types = (
        "cat > received; "
        """echo '{"decision": "block", "reason": "types", "systemMessage": "not reviewed"}'"""
    )
    app = create_repository(project_directory / "app", Stop=lint)
    web = create_repository(project_directory / "web", Stop=types)
    event = {"hook_event_name": "Stop", "session_id": "s"}

    result = HookProcess(forward_to_repositories, cloud_session_environ).run(event)

    assert [json.loads((repository / "received").read_text()) for repository in (app, web)] == [
        event,
        event,
    ]
    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": f"[{app}] `{lint}`:\nlint\n\n[{web}] `{types}`:\ntypes",
        "systemMessage": f"[{web}] `{types}`:\nnot reviewed",
    }


def test_blocks_the_stop_when_it_crashes(project_directory, cloud_session_environ):
    app = create_repository(project_directory / "app", Stop="true")
    (app / ".claude" / "settings.json").write_text("{")

    result = HookProcess(forward_to_repositories, cloud_session_environ).run(
        {"hook_event_name": "Stop"}
    )

    output = json.loads(result.stdout)
    assert output["decision"] == "block"
    assert "JSONDecodeError" in output["reason"]


def test_runs_nothing_outside_a_cloud_session(project_directory, cloud_session_environ):
    create_repository(project_directory / "app", Stop="echo lint >&2; exit 2")

    result = HookProcess(
        forward_to_repositories, cloud_session_environ | {"CLAUDE_CODE_REMOTE": ""}
    ).run({"hook_event_name": "Stop"})

    assert result.stdout == ""
