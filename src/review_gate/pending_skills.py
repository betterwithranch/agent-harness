from review_policy import FINDINGS_REQUIREMENT, ONCE_PER_PUSH_SKILLS, REQUIRED_SKILLS
from skill_run_tracking import SkillRunTracker


def _is_pending(skill_run_tracker: SkillRunTracker, skill_name: str, pushed: set[str]) -> bool:
    coverage = set(skill_run_tracker.coverage_of(skill_name))
    return not coverage or not pushed <= coverage


def find_pending_skills(
    skill_run_tracker: SkillRunTracker, pushed_trees: set[str], pushed_bases: set[str]
) -> tuple[str, ...]:
    return tuple(
        skill_name
        for skill_name in REQUIRED_SKILLS
        if _is_pending(
            skill_run_tracker,
            skill_name,
            pushed_bases if skill_name in ONCE_PER_PUSH_SKILLS else pushed_trees,
        )
    )


def format_pending_skills_notice(skill_names: tuple[str, ...], pushed_commits: set[str]) -> str:
    slash_commands = ", ".join(f"/{skill_name}" for skill_name in skill_names)
    pushed = "".join(f" {commit[:12]}" for commit in sorted(pushed_commits))
    return (
        f"Before pushing{pushed}, run {slash_commands} in this session, from the checkout you "
        "are pushing. code-review and pr-review must have seen the files being pushed, committed "
        "or not, so commit only when the push is ready. simplify runs once for the work since "
        "your last push. Before running them, `git stash -u`, remove, or list in "
        f"`.git/info/exclude` the files you aren't pushing. {FINDINGS_REQUIREMENT}"
    )
