import time

import pytest

from repo_hooks import HookOutcome, Repository, RepoStopCheck, SetUpRecord


@pytest.fixture
def set_up_record(tmp_path, repo):
    return SetUpRecord(tmp_path / "records", "a-session", repo.path)


@pytest.fixture
def stop_payload():
    return {"session_id": "a-session", "hook_event_name": "Stop"}


@pytest.fixture
def deadline():
    return time.monotonic() + 60


def test_set_up_runs_before_the_stop_hooks_and_only_once(
    repo, set_up_record, stop_payload, deadline
):
    repo.commit_hooks(SessionStart="echo start >> log", Stop="echo stop >> log")
    repo.write("new.py", "")

    check = RepoStopCheck(Repository(repo.path), set_up_record, stop_payload, deadline)
    check.outcomes()
    check.outcomes()

    assert (repo.path / "log").read_text() == "start\nstop\nstop\n"


def test_only_the_set_up_hooks_that_failed_run_again(repo, set_up_record, stop_payload, deadline):
    hooks = [
        {"type": "command", "command": "echo >> ok"},
        {"type": "command", "command": "echo >> bad; exit 1"},
    ]
    repo.commit_settings(
        {
            "hooks": {
                "SessionStart": [{"hooks": hooks}],
                "Stop": [{"hooks": [{"type": "command", "command": "true"}]}],
            }
        }
    )
    repo.write("new.py", "")

    check = RepoStopCheck(Repository(repo.path), set_up_record, stop_payload, deadline)
    check.outcomes()
    check.outcomes()

    assert (repo.path / "ok").read_text() == "\n"
    assert (repo.path / "bad").read_text() == "\n\n"


def test_a_blocking_set_up_hook_is_only_reported(repo, set_up_record, stop_payload, deadline):
    repo.commit_hooks(SessionStart="echo no uv >&2; exit 2", Stop="true")
    repo.write("new.py", "")

    check = RepoStopCheck(Repository(repo.path), set_up_record, stop_payload, deadline)

    assert check.outcomes() == [
        HookOutcome.failure(f"[{repo.path}] SessionStart hook `echo no uv >&2; exit 2`:\nno uv"),
        HookOutcome(),
    ]


@pytest.mark.parametrize(
    ("event", "reported"),
    [("Stop", True), ("PostToolUse", False)],
)
def test_a_missing_default_branch_is_reported_only_with_stop_hooks(
    repo, set_up_record, stop_payload, deadline, event, reported
):
    repo.commit_hooks(**{event: "true"})
    repo.git("update-ref", "-d", "refs/remotes/origin/main")
    report = HookOutcome.failure(
        f"[{repo.path}] hooks did not run: no default branch. "
        "Set it with `git remote set-head origin --auto`."
    )

    check = RepoStopCheck(Repository(repo.path), set_up_record, stop_payload, deadline)

    assert check.outcomes() == ([report] if reported else [])


def test_malformed_settings_are_reported(repo, set_up_record, stop_payload, deadline):
    repo.commit_settings({"hooks": {"Stop": [{}]}})
    repo.write("new.py", "")

    check = RepoStopCheck(Repository(repo.path), set_up_record, stop_payload, deadline)

    assert check.outcomes() == [HookOutcome.failure(f"[{repo.path}] hooks did not run: 'hooks'")]
