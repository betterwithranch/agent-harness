import pytest

from review_gate import is_run_cap_reached


@pytest.mark.parametrize(("runs", "reached"), [(2, False), (3, True), (4, True)])
def test_the_cap_is_reached_from_the_third_run_on(runs, reached):
    assert is_run_cap_reached(runs) is reached
