MAX_RUNS = 3


def is_run_cap_reached(run_count: int) -> bool:
    return run_count >= MAX_RUNS


def compose_run_cap_notice(skill_name: str, run_count: int) -> str:
    return (
        f"`{skill_name}` has run {run_count} times, the cap of {MAX_RUNS} runs. "
        "Don't run it again. Fix what it found, or report what remains."
    )
