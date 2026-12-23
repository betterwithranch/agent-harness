from review_gate import compose_run_cap_notice


def test_the_notice_tells_the_agent_to_stop_running_the_skill():
    assert compose_run_cap_notice("code-review", 3) == (
        "`code-review` has run 3 times, the cap of 3 runs. "
        "Don't run it again. Fix what it found, or report what remains."
    )
