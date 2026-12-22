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


def test_a_pr_from_an_unrelated_owner_stops(in_clone, github, repository):
    github.has_open_pulls("colleague:feature", (5, "release"))
    in_clone.git("remote", "add", "colleague", "https://github.com/colleague/app.git")

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(Checkout(), repository)

    assert str(error.value) == (
        "the open PR for feature is #5 from colleague:feature, not from the repository's "
        "owner or your push remote's; ask whether to review it, then run again with its number"
    )


def test_a_pr_from_the_push_remotes_owner_is_used(in_clone, github, repository):
    github.has_open_pulls("me:feature", (9, "release"))
    in_clone.git("remote", "add", "mine", "https://github.com/me/app.git")
    in_clone.git("config", "branch.feature.pushRemote", "mine")

    assert Comparison.open_pull_request(Checkout(), repository) == PullRequest(
        9, "release", "me:feature"
    )


def test_a_pr_number_compares_the_fetched_pr_head():
    comparison = Comparison("origin", "release", 7, PullRequest(7, "release", "octo:feature"))

    assert comparison.revisions == "origin/release...refs/pr-review/7"


@pytest.mark.parametrize("argument", ["7", "#7"])
def test_a_pr_number_may_start_with_a_hash(argument):
    assert pr_number(argument) == 7
