import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from repository_facts.git_push_hooks import (
    NO_COMMIT,
    PUSHED_REF,
    UNREVIEWED_SESSION_ID,
    GitPushHooks,
    probe_git_push_hooks,
)


@pytest.fixture
def answer_git(monkeypatch):
    def answer(hook_list, run_exit_code=0, run_output="", head="a-head-sha\n"):
        outputs = {
            "rev-parse": (0, head, ""),
            "remote": (0, "a-remote-url\n", ""),
            "list": (0, hook_list, ""),
            "run": (run_exit_code, "", run_output),
        }
        ref_lines = []

        def complete_git_command(command, **_):
            subcommand = command[2] if command[1] == "hook" else command[1]
            if subcommand == "run":
                ref_lines.append(Path(command[3].removeprefix("--to-stdin=")).read_text())
            return subprocess.CompletedProcess(command, *outputs[subcommand])

        run = Mock(side_effect=complete_git_command, ref_lines=ref_lines)
        monkeypatch.setattr(subprocess, "run", run)
        return run

    return answer


@pytest.mark.parametrize(("exit_code", "blocks"), [(1, True), (0, False)])
def test_reports_whether_turned_on_hooks_block(answer_git, exit_code, blocks):
    answer_git("a-gate\n", run_exit_code=exit_code, run_output="a-message\n")

    assert probe_git_push_hooks(Path()) == GitPushHooks(["a-gate"], [], blocks, "a-message")


@pytest.mark.parametrize("state", ["disabled", "event-disabled"])
def test_reports_turned_off_hooks_without_running_them(answer_git, state):
    run = answer_git(f"{state}\ta-gate\n")

    hooks = probe_git_push_hooks(Path())

    assert hooks == GitPushHooks([], ["a-gate"])
    run.assert_called_once()


def test_reports_no_hooks_when_git_lists_none(answer_git):
    answer_git("")

    assert probe_git_push_hooks(Path()) == GitPushHooks([], [])


def test_names_a_turned_off_hook_beside_a_turned_on_one(answer_git):
    answer_git("disabled\ta-gate\nanother-check\n")

    hooks = probe_git_push_hooks(Path())

    assert (hooks.turned_on, hooks.turned_off) == (["another-check"], ["a-gate"])


@pytest.mark.parametrize(("head", "pushed_sha"), [("a-head-sha\n", "a-head-sha"), ("", NO_COMMIT)])
def test_gives_the_hooks_the_ref_line_of_a_first_push(answer_git, head, pushed_sha):
    run = answer_git("a-gate\n", head=head)

    probe_git_push_hooks(Path())

    assert run.ref_lines == [f"{PUSHED_REF} {pushed_sha} {PUSHED_REF} {NO_COMMIT}\n"]


def test_runs_the_hooks_for_origin_in_a_session_with_no_reviews(answer_git):
    run = answer_git("a-gate\n")

    probe_git_push_hooks(Path())

    hook_run = run.call_args
    assert hook_run.args[0][-3:] == ["--", "origin", "a-remote-url"]
    assert hook_run.kwargs["env"]["CLAUDE_CODE_SESSION_ID"] == UNREVIEWED_SESSION_ID
