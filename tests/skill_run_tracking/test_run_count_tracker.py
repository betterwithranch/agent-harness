from skill_run_tracking import RunCountTracker


def test_each_added_run_raises_the_count_of_its_skill():
    run_count_tracker = RunCountTracker()

    assert [run_count_tracker.add_run("code-review"), run_count_tracker.add_run("code-review")] == [
        1,
        2,
    ]
    assert run_count_tracker == RunCountTracker({"code-review": 2})


def test_a_skill_that_never_ran_has_a_count_of_zero():
    assert RunCountTracker({"code-review": 1}).count_of("pr-review") == 0
