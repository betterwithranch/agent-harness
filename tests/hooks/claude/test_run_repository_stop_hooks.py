import json

import pytest
from fake_repository import write_fake_repository
from hook_process import HookProcess

from hooks.claude import run_repository_stop_hooks


@pytest.fixture
def cloud_session_environ(start_directory):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(start_directory)}


def test_blocks_with_the_reason_from_each_failing_repository(
    start_directory, cloud_session_environ
):
    app = write_fake_repository(start_directory / "app", Stop="echo lint >&2; exit 2")
    write_fake_repository(start_directory / "clean", Stop="true")
    web = write_fake_repository(start_directory / "web", Stop="echo types >&2; exit 2")

    result = HookProcess(run_repository_stop_hooks, cloud_session_environ).run({})

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": (
            f"[{app}] `echo lint >&2; exit 2`:\nlint\n\n[{web}] `echo types >&2; exit 2`:\ntypes"
        ),
    }


def test_runs_session_start_before_stop(start_directory, cloud_session_environ):
    app = write_fake_repository(
        start_directory / "app", SessionStart="echo start >> log", Stop="echo stop >> log"
    )

    result = HookProcess(run_repository_stop_hooks, cloud_session_environ).run({})

    assert result.stdout == ""
    assert (app / "log").read_text() == "start\nstop\n"


def test_leaves_a_repository_without_stop_hooks_alone(start_directory, cloud_session_environ):
    app = write_fake_repository(start_directory / "app", SessionStart="echo start >> log")

    HookProcess(run_repository_stop_hooks, cloud_session_environ).run({})

    assert (app / "log").exists() is False


def test_runs_nothing_outside_a_cloud_session(start_directory, cloud_session_environ):
    write_fake_repository(start_directory / "app", Stop="echo lint >&2; exit 2")

    result = HookProcess(
        run_repository_stop_hooks, cloud_session_environ | {"CLAUDE_CODE_REMOTE": ""}
    ).run({})

    assert result.stdout == ""


def test_leaves_the_start_repository_to_claude_code(start_directory, cloud_session_environ):
    app = write_fake_repository(start_directory / "app", Stop="echo lint >&2; exit 2")

    result = HookProcess(
        run_repository_stop_hooks, cloud_session_environ | {"CLAUDE_PROJECT_DIR": str(app)}
    ).run({})

    assert result.stdout == ""
