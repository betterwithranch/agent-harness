import subprocess
import sys
from pathlib import Path

import pytest
from git_directory import GitDirectory

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "pr-review" / "scripts" / "get_diff.py"


@pytest.fixture
def get_diff():
    def run(directory: GitDirectory, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments],
            cwd=directory.path,
            capture_output=True,
            text=True,
            check=False,
        )

    return run


class TestCurrentBranch:
    def test_no_open_pr_includes_unpushed_commits_against_the_default_branch(
        self, clone, github, get_diff
    ):
        github.has_open_pull("octo:feature", None)
        clone.commit("unpushed")

        assert get_diff(clone).stdout.splitlines() == [
            "Diff: git diff origin/main...HEAD",
            "Files:",
            "first",
            "released",
            "second",
            "unpushed",
        ]

    def test_the_open_pr_supplies_the_base(self, clone, github, get_diff):
        github.has_open_pull("octo:feature", "release")

        assert get_diff(clone).stdout.splitlines() == [
            "Diff: git diff origin/release...HEAD",
            "Files:",
            "first",
            "second",
        ]

    def test_a_fork_is_queried_by_its_owner_and_the_base_comes_from_upstream(
        self, clone, origin, github, get_diff
    ):
        github.has_open_pull("me:feature", "release")
        fork = clone.path.parent / "me" / "app.git"
        clone.git("clone", "-q", "--mirror", str(origin), str(fork))
        clone.git("remote", "rename", "origin", "upstream")
        clone.git("remote", "add", "origin", str(fork))
        clone.git("config", "branch.feature.remote", "origin")

        assert get_diff(clone).stdout.splitlines() == [
            "Diff: git diff upstream/release...HEAD",
            "Files:",
            "first",
            "second",
        ]

    def test_a_branch_pushed_under_another_name_finds_its_pr(self, clone, github, get_diff):
        github.has_open_pull("octo:local", None)
        github.has_open_pull("octo:feature", "release")
        clone.git("branch", "-m", "local")

        assert get_diff(clone).stdout.splitlines() == [
            "Diff: git diff origin/release...HEAD",
            "Files:",
            "first",
            "second",
        ]

    @pytest.mark.parametrize(
        ("push_remote", "owner"), [("https://github.com/me/app.git", "me"), (".", "octo")]
    )
    def test_a_push_remote_that_is_not_a_remote_name_still_finds_the_pr(
        self, clone, github, get_diff, push_remote, owner
    ):
        github.has_open_pull(f"{owner}:feature", "release")
        clone.git("config", "branch.feature.pushRemote", push_remote)

        assert get_diff(clone).stdout.splitlines() == [
            "Diff: git diff origin/release...HEAD",
            "Files:",
            "first",
            "second",
        ]


class TestPrNumber:
    def test_compares_the_pr_head_from_another_branch(self, clone, github, get_diff):
        github.has_pull(7, "release")
        clone.git("checkout", "-q", "main")

        assert get_diff(clone, "#7").stdout.splitlines() == [
            "Diff: git diff origin/release...origin/pr/7",
            "Files:",
            "first",
            "second",
        ]


@pytest.mark.parametrize("arguments", [(), ("7",)])
def test_a_shallow_single_branch_clone_gets_a_merge_base(
    tmp_path, origin, github, get_diff, arguments
):
    github.has_open_pull("octo:feature", None)
    github.has_pull(7, "main")
    shallow = GitDirectory(tmp_path / "shallow")
    GitDirectory(tmp_path).git(
        "clone", "-q", "--depth=1", "-b", "feature", origin.as_uri(), str(shallow.path)
    )

    assert get_diff(shallow, *arguments).stdout.splitlines()[1:] == [
        "Files:",
        "first",
        "released",
        "second",
    ]


def test_a_failed_query_exits_with_the_error(clone, github, get_diff):
    result = get_diff(clone, "7")

    endpoint = "repos/{owner}/{repo}/pulls/7"
    assert (result.returncode, result.stdout, result.stderr) == (
        1,
        "",
        f"error: `gh api '{endpoint}' --jq .base.ref` failed: no response for {endpoint}\n",
    )
