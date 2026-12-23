from review_gate.run_counts import RunCounts


def find_missing_skills(required_skills: tuple[str, ...], run_counts: RunCounts) -> tuple[str, ...]:
    return tuple(skill for skill in required_skills if not run_counts.count_of(skill))


def missing_skills_message(skills: tuple[str, ...], max_runs: int) -> str:
    names = ", ".join(f"/{skill}" for skill in skills)
    return (
        f"Before pushing, run {names} in this session and fix what it finds. "
        f"Run each at most {max_runs} times."
    )
