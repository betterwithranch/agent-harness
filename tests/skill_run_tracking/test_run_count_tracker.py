import pytest

from skill_run_tracking import RunCountTracker


@pytest.fixture
def run_count_tracker(plugin_environ):
    return RunCountTracker.for_session(plugin_environ, "a-session")


def test_each_added_run_raises_the_count_of_its_skill(run_count_tracker):
    run_counts = [run_count_tracker.add_run("code-review") for _ in range(2)]

    assert run_counts == [1, 2]


def test_an_added_run_is_saved_for_the_session(run_count_tracker, plugin_environ):
    run_count_tracker.add_run("code-review")

    assert RunCountTracker.for_session(plugin_environ, "a-session").add_run("code-review") == 2


def test_adding_a_run_keeps_the_counts_of_other_skills(run_count_tracker):
    run_count_tracker.add_run("code-review")
    run_count_tracker.add_run("pr-review")

    assert run_count_tracker.add_run("code-review") == 2
