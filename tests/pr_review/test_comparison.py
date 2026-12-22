import pytest
from comparison import Comparison
from errors import DiffError
from fake_checkout import FakeCheckout
from fake_repository import FakeRepository
from pull_request import PullRequest

ASK = "ask the user for the PR number to review, then run again with it"
UNRECOGNISED = "where SSH host aliases and ssh.github.com aren't recognised"


def test_no_open_pr_from_the_pushed_to_owner_is_no_pr():
    repository = FakeRepository(pulls={"octo:feature": [PullRequest(3, "release", "octo:feature")]})

    assert Comparison.open_pull_request(FakeCheckout(owner_pushed_to="me"), repository) is None


@pytest.mark.parametrize(("branch", "owner"), [("", "octo"), ("feature", None)])
def test_without_a_known_push_owner_no_pr_is_picked(branch, owner):
    checkout = FakeCheckout(branch=branch, owner_pushed_to=owner)

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(checkout, FakeRepository())

    assert str(error.value) == (
        "can't tell where this checkout pushes: it needs a branch whose push remote is on "
        f"github.com, {UNRECOGNISED}; {ASK}"
    )


def test_two_open_prs_stop_with_their_numbers():
    pulls = [PullRequest(7, "release", "octo:feature"), PullRequest(8, "main", "octo:feature")]

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(FakeCheckout(), FakeRepository(pulls={"octo:feature": pulls}))

    assert str(error.value) == f"several open PRs for feature (#7, #8); {ASK}"


def test_the_one_open_pr_from_the_pushed_to_owner_is_used():
    pull_request = PullRequest(9, "release", "me:feature")
    repository = FakeRepository(pulls={"me:feature": [pull_request]})
    checkout = FakeCheckout(owner_pushed_to="me")

    assert Comparison.open_pull_request(checkout, repository) == pull_request


def test_no_remote_for_the_repository_stops():
    with pytest.raises(DiffError) as error:
        Comparison.find(None, FakeCheckout(remote=None), FakeRepository())

    assert str(error.value) == f"no git remote matches octo/app on github.com, {UNRECOGNISED}"


def test_commits_the_numbered_prs_head_lacks_are_reported_as_not_reviewed():
    repository = FakeRepository(pulls={"octo:topic": [PullRequest(7, "release", "octo:topic")]})
    checkout = FakeCheckout(commits=2)

    assert Comparison.find(7, checkout, repository).unreviewed(checkout) == [
        "Not reviewed: 2 commit(s) on HEAD that the PR's head lacks."
    ]


def test_uncommitted_changes_are_reported_as_not_reviewed():
    checkout = FakeCheckout(uncommitted=True)

    assert Comparison.find(None, checkout, FakeRepository()).unreviewed(checkout) == [
        "Not reviewed: uncommitted changes in this checkout."
    ]


def test_without_a_number_an_empty_diff_is_not_put_down_to_a_merge():
    comparison = Comparison.find(None, FakeCheckout(), FakeRepository())

    assert comparison.no_files == "(none: the head adds nothing to the base)"
