import pytest
from checkout import Checkout
from comparison import Comparison
from errors import DiffError
from get_diff import pr_number
from github import GitHubRepository
from pull_request import PullRequest


@pytest.fixture
def repository():
    return GitHubRepository("octo/app", "main")


def test_a_pr_from_the_default_branch_is_found(in_clone, github, repository):
    github.has_open_pulls("octo:main", (3, "release"))
    in_clone.git("checkout", "-q", "main")

    assert Comparison.open_pull_request(Checkout(), repository) == PullRequest(
        3, "release", "octo:main"
    )


def test_no_pr_is_found_when_only_the_tracked_branch_has_one(in_clone, github, repository):
    github.has_open_pulls("octo:release", (4, "main"))
    in_clone.git("branch", "--set-upstream-to=origin/release")

    assert Comparison.open_pull_request(Checkout(), repository) is None


def test_two_open_prs_stop_with_their_numbers(in_clone, github, repository):
    github.has_open_pulls("octo:feature", (7, "release"), (8, "main"))

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(Checkout(), repository)

    assert str(error.value) == "several open PRs for feature (#7, #8); run again with a number"


def test_a_pr_number_compares_the_fetched_pr_head():
    comparison = Comparison("origin", "release", 7, PullRequest(7, "release", "octo:feature"))

    assert comparison.revisions == "origin/release...refs/pr-review/7"


@pytest.mark.parametrize("argument", ["7", "#7"])
def test_a_pr_number_may_start_with_a_hash(argument):
    assert pr_number(argument) == 7
