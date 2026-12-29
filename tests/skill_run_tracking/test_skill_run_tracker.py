import time
from concurrent.futures import ThreadPoolExecutor

from skill_run_tracking.skill_run_store import SkillRunStore


def test_runs_added_at_the_same_time_are_all_kept(skill_run_tracker, monkeypatch):
    read = SkillRunStore.read

    def read_slowly(skill_run_store):
        runs_by_skill = read(skill_run_store)
        time.sleep(0.05)
        return runs_by_skill

    monkeypatch.setattr(SkillRunStore, "read", read_slowly)
    commits = [f"commit-{number}" for number in range(5)]

    with ThreadPoolExecutor() as executor:
        list(executor.map(skill_run_tracker.add_run, ["code-review"] * 5, commits))

    assert set(skill_run_tracker.checked_out_commits_of("code-review")) == set(commits)


def test_adding_a_run_keeps_the_runs_of_other_skills(skill_run_tracker):
    skill_run_tracker.add_run("code-review", "a-commit")
    skill_run_tracker.add_run("pr-review", "another-commit")

    assert skill_run_tracker.checked_out_commits_of("code-review") == ["a-commit"]


def test_a_skill_that_never_ran_has_no_runs(skill_run_tracker):
    assert skill_run_tracker.checked_out_commits_of("pr-review") == []


def test_keeps_the_commit_of_each_run_including_one_with_none(skill_run_tracker):
    skill_run_tracker.add_run("code-review", "first-commit")
    skill_run_tracker.add_run("code-review", "")

    assert skill_run_tracker.checked_out_commits_of("code-review") == ["first-commit", ""]
