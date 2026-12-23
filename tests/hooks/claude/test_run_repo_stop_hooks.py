import json

import pytest
from checkout import write_checkout_with_hooks
from hook_process import HookProcess

from hooks.claude import run_repo_stop_hooks


@pytest.fixture
def stop_environ(workspace):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(workspace)}


def test_blocks_with_the_reason_from_each_failing_repository(workspace, stop_environ):
    app = write_checkout_with_hooks(workspace / "app", Stop="echo lint >&2; exit 2")
    write_checkout_with_hooks(workspace / "clean", Stop="true")
    web = write_checkout_with_hooks(workspace / "web", Stop="echo types >&2; exit 2")

    result = HookProcess(run_repo_stop_hooks, stop_environ).run({})

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": (
            f"[{app}] `echo lint >&2; exit 2`:\nlint\n\n[{web}] `echo types >&2; exit 2`:\ntypes"
        ),
    }


def test_runs_session_start_before_stop(workspace, stop_environ):
    app = write_checkout_with_hooks(
        workspace / "app", SessionStart="echo start >> log", Stop="echo stop >> log"
    )

    result = HookProcess(run_repo_stop_hooks, stop_environ).run({})

    assert result.stdout == ""
    assert (app / "log").read_text() == "start\nstop\n"


def test_leaves_a_repository_without_stop_hooks_alone(workspace, stop_environ):
    app = write_checkout_with_hooks(workspace / "app", SessionStart="echo start >> log")

    HookProcess(run_repo_stop_hooks, stop_environ).run({})

    assert (app / "log").exists() is False


def test_runs_nothing_outside_a_cloud_session(workspace, stop_environ):
    write_checkout_with_hooks(workspace / "app", Stop="echo lint >&2; exit 2")

    result = HookProcess(run_repo_stop_hooks, stop_environ | {"CLAUDE_CODE_REMOTE": ""}).run({})

    assert result.stdout == ""


def test_leaves_the_start_repository_to_claude_code(workspace, stop_environ):
    app = write_checkout_with_hooks(workspace / "app", Stop="echo lint >&2; exit 2")

    result = HookProcess(run_repo_stop_hooks, stop_environ | {"CLAUDE_PROJECT_DIR": str(app)}).run(
        {}
    )

    assert result.stdout == ""
