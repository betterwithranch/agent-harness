from review_policy import FINDINGS_REQUIREMENT, REQUIRED_SKILLS
from skill_run_tracking import SkillRunTracker


def _is_pending(
    skill_run_tracker: SkillRunTracker, skill_name: str, pushed_commits: set[str]
) -> bool:
    runs = skill_run_tracker.checked_out_commits_of(skill_name)
    return not runs or not pushed_commits <= set(runs)


def find_pending_skills(
    skill_run_tracker: SkillRunTracker, pushed_commits: set[str]
) -> tuple[str, ...]:
    return tuple(
        skill_name
        for skill_name in REQUIRED_SKILLS
        if _is_pending(skill_run_tracker, skill_name, pushed_commits)
    )


def format_pending_skills_notice(skill_names: tuple[str, ...], pushed_commits: set[str]) -> str:
    slash_commands = ", ".join(f"/{skill_name}" for skill_name in skill_names)
    pushed = "".join(f" {commit[:12]}" for commit in sorted(pushed_commits))
    return (
        f"Before pushing{pushed}, commit your changes, then run {slash_commands} in this session, "
        "from the checkout you are pushing. A run counts only for the commit checked out when it "
        f"ran. {FINDINGS_REQUIREMENT}"
    )
