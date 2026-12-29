import subprocess
from unittest.mock import Mock

import pytest

from outgoing_push import OutgoingPush

PUSHED_SHA = "a" * 40
REMOTE_SHA = "b" * 40
NEW_COMMIT = "c" * 40
DELETED_REF_SHA = "0" * 40
HOOK_ARGUMENTS = ["hook", "origin", "a-url"]


@pytest.fixture
def run_git(monkeypatch):
    run = Mock(return_value=subprocess.CompletedProcess("git", 0, stdout=f"{NEW_COMMIT}\n"))
    monkeypatch.setattr(subprocess, "run", run)
    return run


def test_takes_the_remote_from_the_hook_arguments():
    push = OutgoingPush.from_hook_input(HOOK_ARGUMENTS, [])

    assert (push.remote_name, push.remote_url) == ("origin", "a-url")


def test_takes_the_local_sha_of_each_pushed_ref():
    ref_lines = [f"refs/heads/a {PUSHED_SHA} refs/heads/a {REMOTE_SHA}\n"]

    assert OutgoingPush.from_hook_input(HOOK_ARGUMENTS, ref_lines).pushed_shas == [PUSHED_SHA]


def test_leaves_out_deleted_refs():
    ref_lines = [f"(delete) {DELETED_REF_SHA} refs/heads/a {REMOTE_SHA}\n"]

    assert OutgoingPush.from_hook_input(HOOK_ARGUMENTS, ref_lines).pushed_shas == []


def test_asks_git_for_the_pushed_commits_missing_from_the_remote(run_git):
    OutgoingPush("origin", "a-url", [PUSHED_SHA]).find_new_commits()

    run_git.assert_called_once_with(
        ["git", "rev-list", PUSHED_SHA, "--not", "--remotes=origin"],
        capture_output=True,
        text=True,
        check=True,
    )


def test_finds_the_commits_git_lists(run_git):
    assert OutgoingPush("origin", "a-url", [PUSHED_SHA]).find_new_commits() == [NEW_COMMIT]


def test_finds_no_commits_when_nothing_is_pushed(run_git):
    assert OutgoingPush("origin", "a-url", []).find_new_commits() == []


def test_new_tips_are_the_pushed_commits_missing_from_the_remote(monkeypatch):
    def run(command, **_):
        listed = [PUSHED_SHA, REMOTE_SHA] if "--no-walk" in command else [PUSHED_SHA, NEW_COMMIT]
        return subprocess.CompletedProcess(command, 0, stdout="\n".join(listed))

    monkeypatch.setattr(subprocess, "run", Mock(side_effect=run))

    assert OutgoingPush("origin", "a-url", [PUSHED_SHA, REMOTE_SHA]).find_new_tips() == {PUSHED_SHA}


def test_has_no_new_tips_when_nothing_is_pushed(run_git):
    assert OutgoingPush("origin", "a-url", []).find_new_tips() == set()
