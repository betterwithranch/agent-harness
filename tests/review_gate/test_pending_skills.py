from review_gate import find_pending_skills, format_pending_skills_notice
from review_policy import EFFORT_REQUIREMENT, FINDINGS_REQUIREMENT, REQUIRED_SKILLS


def test_a_skill_that_ran_is_not_pending(run_count_tracker):
    run_count_tracker.add_run(REQUIRED_SKILLS[0])

    assert find_pending_skills(run_count_tracker) == REQUIRED_SKILLS[1:]


def test_the_notice_names_the_pending_skills_the_run_cap_and_the_findings_requirement():
    assert format_pending_skills_notice(("code-review", "pr-review")) == (
        "Before pushing, run /code-review, /pr-review in this session. Run each at most 3 "
        f"times. {EFFORT_REQUIREMENT} {FINDINGS_REQUIREMENT}"
    )


def test_the_notice_leaves_out_the_effort_requirement_when_code_review_has_run():
    assert EFFORT_REQUIREMENT not in format_pending_skills_notice(("simplify",))
