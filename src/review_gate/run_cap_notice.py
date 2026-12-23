from review_gate.run_cap import MAX_RUNS


def compose_run_cap_notice(skill: str, runs: int) -> str:
    return (
        f"`{skill}` has run {runs} times, the cap of {MAX_RUNS} runs. "
        "Don't run it again. Fix what it found, or report what remains."
    )
