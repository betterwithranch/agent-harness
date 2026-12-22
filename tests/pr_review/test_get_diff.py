"""The script end to end, as the skill runs it."""

import subprocess
import sys
from pathlib import Path

import pytest
from git_repo import commit, git

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "pr-review" / "scripts" / "get_diff.py"


def get_diff(directory, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
    )


def files(output):
    lines = output.splitlines()
    start = lines.index("Files:") + 1
    end = next((i for i, line in enumerate(lines) if line.startswith("PR #")), len(lines))
    return lines[start:end]


def test_no_open_pr_compares_unpushed_commits_with_the_default_branch(clone, github):
    github.has_repository()
    github.has_open_pulls()
    commit(clone, "unpushed")

    result = get_diff(clone)

    assert "Diff: git diff origin/main...HEAD" in result.stdout
    assert files(result.stdout) == ["first", "released", "second", "unpushed"]


def test_open_pr_supplies_the_base_and_the_description(clone, github):
    github.has_repository()
    github.has_open_pulls(github.has_pull(7, "release"))

    result = get_diff(clone)

    assert "Diff: git diff origin/release...HEAD" in result.stdout
    assert files(result.stdout) == ["first", "second"]
    assert "PR #7: Add b" in result.stdout


def test_pr_number_compares_the_pr_head_from_any_branch(clone, github):
    github.has_repository()
    github.has_pull(7, "release")
    git(clone, "checkout", "-q", "main")

    result = get_diff(clone, "#7")

    assert "Diff: git diff origin/release...origin/pr/7" in result.stdout
    assert files(result.stdout) == ["first", "second"]


def test_fork_checkout_fetches_from_the_queried_repository(tmp_path, clone, origin, github):
    github.has_repository()
    github.has_open_pulls(github.has_pull(7, "release"), owner="me")
    fork = tmp_path / "me" / "app.git"
    git(tmp_path, "clone", "-q", "--mirror", str(origin), str(fork))
    git(clone, "remote", "rename", "origin", "upstream")
    git(clone, "remote", "add", "origin", str(fork))
    git(clone, "config", "branch.feature.remote", "origin")

    result = get_diff(clone)

    assert "Diff: git diff upstream/release...HEAD" in result.stdout


@pytest.mark.parametrize("args", [(), ("7",)])
def test_shallow_single_branch_clone_gets_a_merge_base(tmp_path, origin, github, args):
    github.has_repository()
    github.has_open_pulls()
    github.has_pull(7, "main")
    directory = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "--depth=1", "-b", "feature", origin.as_uri(), str(directory))

    result = get_diff(directory, *args)

    assert result.returncode == 0, result.stderr
    assert files(result.stdout) == ["first", "released", "second"]


def test_failure_is_reported_on_stderr(clone, github):
    result = get_diff(clone, "7")

    assert result.returncode == 1
    assert result.stderr.startswith("error: ")


def test_bad_argument_prints_usage(clone):
    result = get_diff(clone, "seven")

    assert result.returncode == 2
    assert result.stderr.startswith("usage: ")
