import json
import os

import pytest
from git_repo import GitRepo
from hook_process import HookProcess

from hooks.claude import run_repo_stop_hooks


@pytest.fixture
def stop_payload():
    return {"session_id": "a-session", "hook_event_name": "Stop"}


@pytest.fixture
def stop_environ(plugin_environ, workspace):
    return {
        "PATH": os.environ["PATH"],
        "CLAUDE_CODE_REMOTE": "true",
        "CLAUDE_PROJECT_DIR": str(workspace),
    } | plugin_environ


def test_blocks_on_a_failing_check_in_a_changed_repository(repo, stop_environ, stop_payload):
    repo.commit_hooks(Stop="echo lint failed >&2; exit 2")
    repo.write("new.py", "")

    result = HookProcess(run_repo_stop_hooks, stop_environ).run(stop_payload)

    assert result.returncode == 0
    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": f"[{repo.path}] Stop hook `echo lint failed >&2; exit 2`:\nlint failed",
    }


def test_says_nothing_about_an_unchanged_repository(repo, stop_environ, stop_payload):
    repo.commit_hooks(Stop="exit 2")

    result = HookProcess(run_repo_stop_hooks, stop_environ).run(stop_payload)

    assert result.returncode == 0
    assert result.stdout == ""


def test_one_repositorys_broken_settings_do_not_hide_anothers_block(
    workspace, repo, stop_environ, stop_payload
):
    repo.commit_settings({"hooks": {"Stop": [{}]}})
    repo.write("new.py", "")
    other = GitRepo(workspace / "other")
    other.commit_hooks(Stop="exit 2")
    other.write("new.py", "")

    result = HookProcess(run_repo_stop_hooks, stop_environ).run(stop_payload)

    assert json.loads(result.stdout) == {
        "decision": "block",
        "reason": f"[{other.path}] Stop hook `exit 2`:\n",
        "systemMessage": f"[{repo.path}] hooks did not run: 'hooks'",
    }


@pytest.mark.parametrize(
    ("printed", "reported"),
    [
        (
            '{"hookSpecificOutput": {"additionalContext": "more"}}',
            lambda label: {
                "hookSpecificOutput": {
                    "hookEventName": "Stop",
                    "additionalContext": f"{label}: more",
                }
            },
        ),
        (
            '{"continue": false, "stopReason": "enough"}',
            lambda label: {"continue": False, "stopReason": f"{label}: enough"},
        ),
    ],
)
def test_passes_on_how_a_hook_steers_the_turn(repo, stop_environ, stop_payload, printed, reported):
    command = f"echo '{printed}'"
    repo.commit_hooks(Stop=command)
    repo.write("new.py", "")

    result = HookProcess(run_repo_stop_hooks, stop_environ).run(stop_payload)

    assert json.loads(result.stdout) == reported(f"[{repo.path}] Stop hook `{command}`")
