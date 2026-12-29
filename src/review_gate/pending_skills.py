from review_policy import EFFORT_REQUIREMENT, FINDINGS_REQUIREMENT, REQUIRED_SKILLS
from review_policy.run_cap import RUN_CAP
from skill_run_tracking import RunCountTracker


def find_pending_skills(run_count_tracker: RunCountTracker) -> tuple[str, ...]:
    return tuple(
        skill_name for skill_name in REQUIRED_SKILLS if not run_count_tracker.count_of(skill_name)
    )


def format_pending_skills_notice(skill_names: tuple[str, ...]) -> str:
    slash_commands = ", ".join(f"/{skill_name}" for skill_name in skill_names)
    effort_requirement = f"{EFFORT_REQUIREMENT} " if "code-review" in skill_names else ""
    return (
        f"Before pushing, run {slash_commands} in this session. "
        f"Run each at most {RUN_CAP} times. {effort_requirement}{FINDINGS_REQUIREMENT}"
    )
