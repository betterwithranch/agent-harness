import io
import sys
from unittest.mock import Mock

import pytest

import check_required_skills
from outgoing_push import OutgoingPush
from review_gate import format_pending_skills_notice
from review_policy import REQUIRED_SKILLS


@pytest.fixture(autouse=True)
def claude_code_session(plugin_data_directory, session_id, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session_id)


@pytest.fixture(autouse=True)
def push_of_one_commit(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    monkeypatch.setattr(OutgoingPush, "find_pushed_commits", Mock(return_value={"pushed-commit"}))


def test_fails_and_names_the_pending_skills():
    with pytest.raises(SystemExit) as blocked:
        check_required_skills.main()

    assert blocked.value.code == format_pending_skills_notice(REQUIRED_SKILLS)


def test_passes_after_every_required_skill_saw_the_pushed_commit(skill_run_tracker):
    for skill_name in REQUIRED_SKILLS:
        skill_run_tracker.add_run(skill_name, ["pushed-commit"])

    check_required_skills.main()
