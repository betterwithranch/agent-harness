import pytest

from review_gate import find_pending_skills, format_pending_skills_notice
from review_policy import FINDINGS_REQUIREMENT, REQUIRED_SKILLS


@pytest.fixture
def reviewed_tree(skill_run_tracker):
    for skill_name in REQUIRED_SKILLS:
        skill_run_tracker.add_run(skill_name, "reviewed-tree")
    return "reviewed-tree"


def test_a_skill_that_never_ran_is_pending_even_with_no_pushed_tree(skill_run_tracker):
    skill_run_tracker.add_run(REQUIRED_SKILLS[0], "")

    assert find_pending_skills(skill_run_tracker, set()) == REQUIRED_SKILLS[1:]


def test_no_skill_is_pending_for_a_tree_every_skill_saw(skill_run_tracker, reviewed_tree):
    assert find_pending_skills(skill_run_tracker, {reviewed_tree}) == ()


def test_every_skill_is_pending_for_a_tree_changed_after_their_runs(
    skill_run_tracker, reviewed_tree
):
    pushed_trees = {reviewed_tree, "later-tree"}

    assert find_pending_skills(skill_run_tracker, pushed_trees) == REQUIRED_SKILLS


def test_the_notice_names_the_commits_the_pending_skills_and_the_findings():
    assert format_pending_skills_notice(("code-review", "pr-review"), {"b" * 40, "a" * 40}) == (
        "Before pushing aaaaaaaaaaaa bbbbbbbbbbbb, run /code-review, /pr-review in this session, "
        "from the checkout you are pushing. A run counts for the files in the checkout when it "
        "ran, committed or not, so commit only when the push is ready. Before running them, `git "
        f"stash -u`, remove, or list in `.git/info/exclude` the files you aren't pushing. {FINDINGS_REQUIREMENT}"
    )
