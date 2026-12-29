SUFFICIENT_EFFORT_LEVELS = ("medium", "high", "xhigh", "max", "ultra")
EFFORT_REQUIREMENT = (
    "Give `code-review` an effort of `medium` or higher as its first argument. "
    "A run with no effort level is blocked too, because it reuses the last level typed."
)


def is_effort_too_low(skill_name: str, skill_args: str) -> bool:
    arguments = skill_args.split()
    return skill_name == "code-review" and (
        not arguments or arguments[0] not in SUFFICIENT_EFFORT_LEVELS
    )
