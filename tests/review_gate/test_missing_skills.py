import pytest

from review_gate.missing_skills import find_missing_skills, missing_skills_message
from review_gate.run_counts import RunCounts

REQUIRED_SKILLS = ("code-review", "pr-review")


@pytest.fixture
def run_counts(tmp_path):
    return RunCounts(tmp_path, "a-session")


def test_every_required_skill_is_missing_before_any_run(run_counts):
    assert find_missing_skills(REQUIRED_SKILLS, run_counts) == REQUIRED_SKILLS


def test_a_skill_that_ran_is_not_missing(run_counts):
    run_counts.increment("code-review")

    assert find_missing_skills(REQUIRED_SKILLS, run_counts) == ("pr-review",)


def test_nothing_is_missing_after_every_required_skill_ran(run_counts):
    run_counts.increment("code-review")
    run_counts.increment("pr-review")

    assert find_missing_skills(REQUIRED_SKILLS, run_counts) == ()


def test_the_message_names_the_missing_skills():
    message = missing_skills_message(("code-review", "pr-review"), max_runs=4)

    assert "run /code-review, /pr-review in this session" in message


def test_the_message_names_the_maximum_runs():
    message = missing_skills_message(("code-review",), max_runs=4)

    assert "at most 4 times" in message
