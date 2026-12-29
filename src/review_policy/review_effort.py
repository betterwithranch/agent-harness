SUFFICIENT_EFFORT_LEVELS = ("medium", "high", "xhigh", "max", "ultra")
EFFORT_REQUIREMENT = (
    "Give `code-review` an effort of `medium` or higher as its first argument. "
    "A run with no effort level is blocked too, because it reuses the last level typed."
)


def is_effort_too_low(skill_name: str, skill_args: str) -> bool:
    return skill_name == "code-review" and (
        skill_args.split()[:1] not in [[level] for level in SUFFICIENT_EFFORT_LEVELS]
    )
