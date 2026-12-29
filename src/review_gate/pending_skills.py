from review_policy import FINDINGS_REQUIREMENT, REQUIRED_SKILLS, is_run_cap_reached
from review_policy.run_cap import RUN_CAP
from skill_run_tracking import SkillRunTracker


def _is_pending(
    skill_run_tracker: SkillRunTracker, skill_name: str, pushed_commits: set[str]
) -> bool:
    run_count = skill_run_tracker.count_of(skill_name)
    if not run_count:
        return True
    if is_run_cap_reached(run_count):
        return False
    return not pushed_commits <= skill_run_tracker.commits_seen_by(skill_name)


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
        f"Before pushing{pushed}, commit your changes, then run {slash_commands} in this session, from "
        "the checkout you are pushing. A run counts only for the commit checked out when it "
        f"ran. Run each at most {RUN_CAP} times. {FINDINGS_REQUIREMENT}"
    )
