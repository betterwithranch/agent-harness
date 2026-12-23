import json

import pytest
from create_repository import create_repository
from hook_process import HookProcess

from hooks.claude import forward_to_repositories


@pytest.fixture
def cloud_session_environ(project_directory):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(project_directory)}


def test_blocks_the_stop_with_every_block_reason(project_directory, cloud_session_environ):
    app = create_repository(project_directory / "app", Stop="echo lint >&2; exit 2")
    web = create_repository(project_directory / "web", Stop="echo types >&2; exit 2")

    result = HookProcess(forward_to_repositories, cloud_session_environ).run(
        {"hook_event_name": "Stop"}
    )

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": (
            f"[{app}] `echo lint >&2; exit 2`:\nlint\n\n[{web}] `echo types >&2; exit 2`:\ntypes"
        ),
    }


def test_passes_system_messages_back(project_directory, cloud_session_environ):
    command = """echo '{"systemMessage": "not reviewed"}'"""
    app = create_repository(project_directory / "app", Stop=command)

    result = HookProcess(forward_to_repositories, cloud_session_environ).run(
        {"hook_event_name": "Stop"}
    )

    assert json.loads(result.stdout) == {"systemMessage": f"[{app}] `{command}`:\nnot reviewed"}


def test_says_nothing_when_no_hook_blocks(project_directory, cloud_session_environ):
    create_repository(project_directory / "app", Stop="true")

    result = HookProcess(forward_to_repositories, cloud_session_environ).run(
        {"hook_event_name": "Stop"}
    )

    assert result.stdout == ""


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
