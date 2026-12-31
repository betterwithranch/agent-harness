import pytest

from review_gate import find_pending_skills, format_pending_skills_notice
from review_policy import FINDINGS_REQUIREMENT, REQUIRED_SKILLS


@pytest.fixture
def reviewed_tree(skill_run_tracker):
    skill_run_tracker.add_run("code-review", "reviewed-tree")
    skill_run_tracker.add_run("pr-review", "reviewed-tree")
    skill_run_tracker.add_run("simplify", "pushed-base")
    return "reviewed-tree"


def test_a_skill_that_never_ran_is_pending_even_with_nothing_pushed(skill_run_tracker):
    skill_run_tracker.add_run(REQUIRED_SKILLS[0], "")

    assert find_pending_skills(skill_run_tracker, set(), set()) == REQUIRED_SKILLS[1:]


def test_no_skill_is_pending_for_a_tree_and_base_they_cover(skill_run_tracker, reviewed_tree):
    assert find_pending_skills(skill_run_tracker, {reviewed_tree}, {"pushed-base"}) == ()


def test_only_the_once_per_push_skill_still_covers_a_changed_tree(skill_run_tracker, reviewed_tree):
    pending = find_pending_skills(skill_run_tracker, {"later-tree"}, {"pushed-base"})

    assert pending == ("code-review", "pr-review")


def test_the_once_per_push_skill_is_pending_for_work_from_a_newer_base(
    skill_run_tracker, reviewed_tree
):
    pending = find_pending_skills(skill_run_tracker, {reviewed_tree}, {"newer-base"})

    assert pending == ("simplify",)


def test_the_notice_names_the_commits_the_pending_skills_and_the_findings():
    assert format_pending_skills_notice(("code-review", "pr-review"), {"b" * 40, "a" * 40}) == (
        "Before pushing aaaaaaaaaaaa bbbbbbbbbbbb, run /code-review, /pr-review in this session, "
        "from the checkout you are pushing. code-review and pr-review must have seen the files "
        "being pushed, committed or not, so commit only when the push is ready. simplify runs once "
        "for the work since your last push. Before running them, `git stash -u`, remove, or list "
        f"in `.git/info/exclude` the files you aren't pushing. {FINDINGS_REQUIREMENT}"
    )
