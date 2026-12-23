import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from skill_run_tracking import RunCountTracker
from skill_run_tracking.run_count_store import RunCountStore


@pytest.fixture
def run_count_tracker(plugin_environ):
    return RunCountTracker.for_session(plugin_environ, "a-session")


def test_each_added_run_raises_the_count_of_its_skill(run_count_tracker):
    run_counts = [run_count_tracker.add_run("code-review") for _ in range(2)]

    assert run_counts == [1, 2]


def test_runs_added_at_the_same_time_are_all_counted(run_count_tracker, monkeypatch):
    read = RunCountStore.read

    def read_slowly(run_count_store):
        counts_by_skill = read(run_count_store)
        time.sleep(0.05)
        return counts_by_skill

    monkeypatch.setattr(RunCountStore, "read", read_slowly)

    with ThreadPoolExecutor() as executor:
        run_counts = list(executor.map(run_count_tracker.add_run, ["code-review"] * 5))

    assert sorted(run_counts) == [1, 2, 3, 4, 5]


def test_an_added_run_is_saved_for_the_session(run_count_tracker, plugin_environ):
    run_count_tracker.add_run("code-review")

    assert RunCountTracker.for_session(plugin_environ, "a-session").add_run("code-review") == 2


def test_adding_a_run_keeps_the_counts_of_other_skills(run_count_tracker):
    run_count_tracker.add_run("code-review")
    run_count_tracker.add_run("pr-review")

    assert run_count_tracker.add_run("code-review") == 2


def test_a_skill_that_never_ran_has_a_count_of_zero(run_count_tracker):
    assert run_count_tracker.count_of("pr-review") == 0
