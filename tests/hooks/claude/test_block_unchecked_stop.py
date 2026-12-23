import json

import pytest
from create_repository import create_repository
from hook_process import HookProcess

from hooks.claude import block_unchecked_stop


@pytest.fixture
def cloud_session_environ(project_directory):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(project_directory)}


def test_blocks_the_stop_with_every_failure(project_directory, cloud_session_environ):
    app = create_repository(project_directory / "app", Stop="echo lint >&2; exit 2")
    web = create_repository(project_directory / "web", Stop="echo types >&2; exit 2")

    result = HookProcess(block_unchecked_stop, cloud_session_environ).run({})

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": (
            f"[{app}] `echo lint >&2; exit 2`:\nlint\n\n[{web}] `echo types >&2; exit 2`:\ntypes"
        ),
    }


def test_says_nothing_when_every_check_passes(project_directory, cloud_session_environ):
    create_repository(project_directory / "app", Stop="true")

    result = HookProcess(block_unchecked_stop, cloud_session_environ).run({})

    assert result.stdout == ""


def test_gives_session_start_hooks_a_session_start_event(project_directory, cloud_session_environ):
    app = create_repository(project_directory / "app", SessionStart="cat > started", Stop="true")

    HookProcess(block_unchecked_stop, cloud_session_environ).run(
        {"session_id": "s", "hook_event_name": "Stop"}
    )

    assert json.loads((app / "started").read_text()) == {
        "session_id": "s",
        "hook_event_name": "SessionStart",
        "source": "startup",
    }


def test_blocks_the_stop_when_it_crashes(project_directory, cloud_session_environ):
    app = create_repository(project_directory / "app", Stop="true")
    (app / ".claude" / "settings.json").write_text("{")

    result = HookProcess(block_unchecked_stop, cloud_session_environ).run({})

    assert result.returncode == 2
    assert "JSONDecodeError" in result.stderr


def test_runs_nothing_outside_a_cloud_session(project_directory, cloud_session_environ):
    create_repository(project_directory / "app", Stop="echo lint >&2; exit 2")

    result = HookProcess(
        block_unchecked_stop, cloud_session_environ | {"CLAUDE_CODE_REMOTE": ""}
    ).run({})

    assert result.stdout == ""
