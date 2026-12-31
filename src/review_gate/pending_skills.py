from review_policy import FINDINGS_REQUIREMENT, REQUIRED_SKILLS
from skill_run_tracking import SkillRunTracker


def _is_pending(
    skill_run_tracker: SkillRunTracker, skill_name: str, pushed_trees: set[str]
) -> bool:
    reviewed_trees = skill_run_tracker.reviewed_trees_of(skill_name)
    return not reviewed_trees or not pushed_trees <= set(reviewed_trees)


def find_pending_skills(
    skill_run_tracker: SkillRunTracker, pushed_trees: set[str]
) -> tuple[str, ...]:
    return tuple(
        skill_name
        for skill_name in REQUIRED_SKILLS
        if _is_pending(skill_run_tracker, skill_name, pushed_trees)
    )


def format_pending_skills_notice(skill_names: tuple[str, ...], pushed_commits: set[str]) -> str:
    slash_commands = ", ".join(f"/{skill_name}" for skill_name in skill_names)
    pushed = "".join(f" {commit[:12]}" for commit in sorted(pushed_commits))
    return (
        f"Before pushing{pushed}, run {slash_commands} in this session, from the checkout you "
        "are pushing. A run counts for the files in the checkout when it ran, committed or not, "
        "so commit only when the push is ready. Before running them, `git stash -u`, remove, or "
        f"list in `.git/info/exclude` the files you aren't pushing. {FINDINGS_REQUIREMENT}"
    )
