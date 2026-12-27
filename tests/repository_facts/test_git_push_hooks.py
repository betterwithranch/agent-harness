import subprocess
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, Mock

import pytest

from repository_facts.git_push_hooks import (
    NO_COMMIT,
    PUSHED_REF,
    UNREVIEWED_SESSION_ID,
    GitPushHooks,
    probe_git_push_hooks,
)

A_GATE_LISTED = subprocess.CompletedProcess([], 0, "a-gate\n", "")
A_REMOTE_URL = subprocess.CompletedProcess([], 0, "a-remote-url\n", "")
A_HEAD = subprocess.CompletedProcess([], 0, "a-head-sha\n", "")
A_PASSING_RUN = subprocess.CompletedProcess([], 0, "", "")


@pytest.fixture
def git(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    return run


@pytest.fixture
def ref_lines_file(monkeypatch):
    temporary_file = MagicMock()
    monkeypatch.setattr(tempfile, "NamedTemporaryFile", temporary_file)
    return temporary_file.return_value.__enter__.return_value


@pytest.mark.parametrize(("exit_code", "blocks"), [(1, True), (0, False)])
def test_reports_whether_turned_on_hooks_block(git, exit_code, blocks):
    hook_run = subprocess.CompletedProcess([], exit_code, "", "a-message\n")
    git.side_effect = [A_GATE_LISTED, A_REMOTE_URL, A_HEAD, hook_run]

    assert probe_git_push_hooks(Path()) == GitPushHooks(["a-gate"], [], blocks, "a-message")


@pytest.mark.parametrize(
    ("exit_code", "message", "asks_for_reviews"),
    [
        (1, "Run /code-review, /pr-review and /simplify.", True),
        (1, "Run /code-review.", False),
        (0, "Run /code-review, /pr-review and /simplify.", False),
    ],
)
def test_reports_a_gate_that_asks_for_every_required_review(
    git, exit_code, message, asks_for_reviews
):
    hook_run = subprocess.CompletedProcess([], exit_code, "", message)
    git.side_effect = [A_GATE_LISTED, A_REMOTE_URL, A_HEAD, hook_run]

    assert probe_git_push_hooks(Path()).asks_for_reviews == asks_for_reviews


@pytest.mark.parametrize("state", ["disabled", "event-disabled"])
def test_reports_turned_off_hooks_without_running_them(git, state):
    git.return_value = subprocess.CompletedProcess([], 0, f"{state}\ta-gate\n", "")

    hooks = probe_git_push_hooks(Path())

    assert hooks == GitPushHooks([], ["a-gate"])
    git.assert_called_once()


def test_reports_no_hooks_when_git_lists_none(git):
    git.return_value = subprocess.CompletedProcess([], 1, "", "")

    assert probe_git_push_hooks(Path()) == GitPushHooks([], [])


def test_names_a_turned_off_hook_beside_a_turned_on_one(git):
    listing = subprocess.CompletedProcess([], 0, "disabled\ta-gate\nanother-check\n", "")
    git.side_effect = [listing, A_REMOTE_URL, A_HEAD, A_PASSING_RUN]

    hooks = probe_git_push_hooks(Path())

    assert (hooks.turned_on, hooks.turned_off) == (["another-check"], ["a-gate"])


@pytest.mark.parametrize(("head", "pushed_sha"), [("a-head-sha\n", "a-head-sha"), ("", NO_COMMIT)])
def test_gives_the_hooks_the_ref_line_of_a_first_push(git, ref_lines_file, head, pushed_sha):
    head_lookup = subprocess.CompletedProcess([], 0, head, "")
    git.side_effect = [A_GATE_LISTED, A_REMOTE_URL, head_lookup, A_PASSING_RUN]

    probe_git_push_hooks(Path())

    ref_lines_file.write.assert_called_once_with(
        f"{PUSHED_REF} {pushed_sha} {PUSHED_REF} {NO_COMMIT}\n"
    )


def test_runs_the_hooks_for_origin_in_a_session_with_no_reviews(git):
    git.side_effect = [A_GATE_LISTED, A_REMOTE_URL, A_HEAD, A_PASSING_RUN]

    probe_git_push_hooks(Path())

    hook_run = git.call_args
    assert hook_run.args[0][-3:] == ["--", "origin", "a-remote-url"]
    assert hook_run.kwargs["env"]["CLAUDE_CODE_SESSION_ID"] == UNREVIEWED_SESSION_ID
