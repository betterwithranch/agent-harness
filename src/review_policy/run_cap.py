RUN_CAP = 3


def is_run_cap_reached(run_count: int) -> bool:
    return run_count >= RUN_CAP


def compose_run_cap_notice(skill_name: str, run_count: int) -> str:
    return (
        f"`{skill_name}` has run {run_count} times, the cap of {RUN_CAP} runs. "
        "Don't run it again. Fix what it found, or report what remains."
    )
