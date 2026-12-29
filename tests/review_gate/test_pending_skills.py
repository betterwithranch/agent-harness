import pytest

from review_gate import find_pending_skills, format_pending_skills_notice
from review_policy import FINDINGS_REQUIREMENT, REQUIRED_SKILLS


@pytest.fixture
def reviewed_commit(skill_run_tracker):
    for skill_name in REQUIRED_SKILLS:
        skill_run_tracker.add_run(skill_name, "reviewed-commit")
    return "reviewed-commit"


def test_a_skill_that_never_ran_is_pending_even_with_no_pushed_commit(skill_run_tracker):
    skill_run_tracker.add_run(REQUIRED_SKILLS[0], "")

    assert find_pending_skills(skill_run_tracker, set()) == REQUIRED_SKILLS[1:]


def test_no_skill_is_pending_for_a_commit_every_skill_saw(skill_run_tracker, reviewed_commit):
    assert find_pending_skills(skill_run_tracker, {reviewed_commit}) == ()


def test_every_skill_is_pending_for_a_commit_made_after_their_runs(
    skill_run_tracker, reviewed_commit
):
    pushed_commits = {reviewed_commit, "later-commit"}

    assert find_pending_skills(skill_run_tracker, pushed_commits) == REQUIRED_SKILLS


def test_a_skill_at_the_run_cap_is_not_pending_for_a_later_commit(
    skill_run_tracker, reviewed_commit
):
    skill_run_tracker.add_run(REQUIRED_SKILLS[0], "")
    skill_run_tracker.add_run(REQUIRED_SKILLS[0], "")

    assert find_pending_skills(skill_run_tracker, {"later-commit"}) == REQUIRED_SKILLS[1:]


def test_the_notice_names_the_commits_the_pending_skills_the_cap_and_the_findings():
    assert format_pending_skills_notice(("code-review", "pr-review"), {"b" * 40, "a" * 40}) == (
        "Before pushing aaaaaaaaaaaa bbbbbbbbbbbb, commit your changes, then run /code-review, /pr-review in this session, "
        "from the checkout you are pushing. A run counts only for the commit checked out when "
        f"it ran. Run each at most 3 times. {FINDINGS_REQUIREMENT}"
    )
