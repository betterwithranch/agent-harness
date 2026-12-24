import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from repository_audit.git_push_hooks import (
    NO_COMMIT,
    UNREVIEWED_SESSION_ID,
    GitPushHooks,
    GitPushHooksStatus,
    check_git_push_hooks,
)


@pytest.fixture
def answer_git(monkeypatch):
    def answer(hook_list, run_exit_code=0, run_output=""):
        outputs = {
            "rev-parse": (0, "a-head-sha\n", ""),
            "remote": (0, "a-remote-url\n", ""),
            "list": (0, hook_list, ""),
            "run": (run_exit_code, "", run_output),
        }

        def complete(command, **_):
            subcommand = command[2] if command[1] == "hook" else command[1]
            return subprocess.CompletedProcess(command, *outputs[subcommand])

        run = Mock(side_effect=complete)
        monkeypatch.setattr(subprocess, "run", run)
        return run

    return answer


@pytest.mark.parametrize(
    ("exit_code", "status"), [(1, GitPushHooksStatus.BLOCKS), (0, GitPushHooksStatus.PASSES)]
)
def test_reports_whether_turned_on_hooks_block(answer_git, exit_code, status):
    answer_git("a-gate\n", run_exit_code=exit_code, run_output="a-message\n")

    assert check_git_push_hooks(Path()) == GitPushHooks(status, ["a-gate"], [], "a-message")


@pytest.mark.parametrize("state", ["disabled", "event-disabled"])
def test_reports_turned_off_hooks_without_running_them(answer_git, state):
    run = answer_git(f"{state}\ta-gate\n")

    hooks = check_git_push_hooks(Path())

    assert hooks == GitPushHooks(GitPushHooksStatus.TURNED_OFF, [], ["a-gate"])
    run.assert_called_once()


def test_reports_missing_hooks(answer_git):
    answer_git("")

    assert check_git_push_hooks(Path()) == GitPushHooks(GitPushHooksStatus.MISSING, [], [])


def test_names_a_turned_off_hook_beside_a_turned_on_one(answer_git):
    answer_git("disabled\ta-gate\nanother-check\n")

    hooks = check_git_push_hooks(Path())

    assert (hooks.turned_on, hooks.turned_off) == (["another-check"], ["a-gate"])


def test_runs_the_hooks_as_a_first_push_in_a_session_with_no_reviews(answer_git):
    run = answer_git("a-gate\n")

    check_git_push_hooks(Path())

    hook_run = run.call_args
    assert hook_run.args[0] == [
        *("git", "hook", "run", "--to-stdin=/dev/stdin", "pre-push", "--"),
        *("origin", "a-remote-url"),
    ]
    assert hook_run.kwargs["input"] == f"refs/heads/main a-head-sha refs/heads/main {NO_COMMIT}\n"
    assert hook_run.kwargs["env"]["CLAUDE_CODE_SESSION_ID"] == UNREVIEWED_SESSION_ID
