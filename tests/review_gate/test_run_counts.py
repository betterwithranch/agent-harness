from review_gate import RunCounts


def test_each_added_run_raises_the_count_of_its_skill():
    run_counts = RunCounts()

    assert [run_counts.add_run("code-review"), run_counts.add_run("code-review")] == [1, 2]
    assert run_counts == RunCounts({"code-review": 2})


def test_a_skill_that_never_ran_has_a_count_of_zero():
    assert RunCounts({"code-review": 1}).count_of("pr-review") == 0
