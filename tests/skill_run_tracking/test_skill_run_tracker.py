import time
from concurrent.futures import ThreadPoolExecutor

from skill_run_tracking.skill_run_store import SkillRunStore


def test_each_added_run_raises_the_count_of_its_skill(skill_run_tracker):
    run_counts = [skill_run_tracker.add_run("code-review", []) for _ in range(2)]

    assert run_counts == [1, 2]


def test_runs_added_at_the_same_time_are_all_counted(skill_run_tracker, monkeypatch):
    read = SkillRunStore.read

    def read_slowly(skill_run_store):
        runs_by_skill = read(skill_run_store)
        time.sleep(0.05)
        return runs_by_skill

    monkeypatch.setattr(SkillRunStore, "read", read_slowly)

    with ThreadPoolExecutor() as executor:
        run_counts = list(executor.map(skill_run_tracker.add_run, ["code-review"] * 5, [[]] * 5))

    assert sorted(run_counts) == [1, 2, 3, 4, 5]


def test_adding_a_run_keeps_the_counts_of_other_skills(skill_run_tracker):
    skill_run_tracker.add_run("code-review", [])
    skill_run_tracker.add_run("pr-review", [])

    assert skill_run_tracker.add_run("code-review", []) == 2


def test_a_skill_that_never_ran_has_a_count_of_zero(skill_run_tracker):
    assert skill_run_tracker.count_of("pr-review") == 0


def test_a_skill_has_seen_the_commits_of_all_its_runs(skill_run_tracker):
    skill_run_tracker.add_run("code-review", ["first-commit"])
    skill_run_tracker.add_run("code-review", ["second-commit"])

    assert skill_run_tracker.commits_seen_by("code-review") == {"first-commit", "second-commit"}
