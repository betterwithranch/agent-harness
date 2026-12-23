import pytest

from review_policy import compose_run_cap_notice, is_run_cap_reached


@pytest.mark.parametrize(("run_count", "is_reached"), [(2, False), (3, True), (4, True)])
def test_the_cap_is_reached_from_the_third_run_on(run_count, is_reached):
    assert is_run_cap_reached(run_count) is is_reached


def test_the_notice_tells_the_agent_to_stop_running_the_skill():
    assert compose_run_cap_notice("code-review", 3) == (
        "`code-review` has run 3 times, the cap of 3 runs. "
        "Don't run it again. Fix what it found, or report what remains."
    )
