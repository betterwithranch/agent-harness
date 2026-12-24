from review_gate import find_pending_skills, format_pending_skills_notice
from review_policy import REQUIRED_SKILLS


def test_a_skill_that_ran_is_not_pending(run_count_tracker):
    run_count_tracker.add_run(REQUIRED_SKILLS[0])

    assert find_pending_skills(run_count_tracker) == REQUIRED_SKILLS[1:]


def test_the_notice_names_the_pending_skills_and_the_run_cap():
    assert format_pending_skills_notice(("code-review", "pr-review")) == (
        "Before pushing, run /code-review, /pr-review in this session. Run each at most 3 "
        "times. Every finding from a review of your own changes is either fixed, or reported to "
        "the user as skipped with the reason. A finding judged false may be skipped and is still "
        "reported. A subagent passes its skipped findings and reasons back to its caller."
    )
