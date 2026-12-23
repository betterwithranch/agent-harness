import pytest

from review_gate import compose_pending_skills_notice, find_pending_skills
from review_policy import REQUIRED_SKILLS
from skill_run_tracking import RunCountTracker


@pytest.fixture
def run_count_tracker(plugin_environ):
    return RunCountTracker.for_session(plugin_environ, "a-session")


def test_every_required_skill_is_pending_before_any_run(run_count_tracker):
    assert find_pending_skills(run_count_tracker) == REQUIRED_SKILLS


def test_a_skill_that_ran_is_not_pending(run_count_tracker):
    run_count_tracker.add_run(REQUIRED_SKILLS[0])

    assert find_pending_skills(run_count_tracker) == REQUIRED_SKILLS[1:]


def test_nothing_is_pending_after_every_required_skill_ran(run_count_tracker):
    for skill_name in REQUIRED_SKILLS:
        run_count_tracker.add_run(skill_name)

    assert find_pending_skills(run_count_tracker) == ()


def test_the_notice_names_the_pending_skills_and_the_run_cap():
    assert compose_pending_skills_notice(("code-review", "pr-review")) == (
        "Before pushing, run /code-review, /pr-review in this session and fix what it "
        "finds. Run each at most 3 times."
    )
