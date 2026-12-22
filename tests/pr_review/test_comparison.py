import pytest
from comparison import Comparison
from errors import DiffError
from fake_checkout import FakeCheckout
from fake_repository import FakeRepository
from pull_request import PullRequest

ASK = "ask the user for the PR number to review, then run again with it"


def test_without_a_push_owner_the_repository_owners_pr_is_used():
    pull_request = PullRequest(3, "release", "octo:feature")
    repository = FakeRepository(pulls={"octo:feature": [pull_request]})
    checkout = FakeCheckout(owner_pushed_to=None)

    assert Comparison.open_pull_request(checkout, repository) == pull_request


def test_without_a_current_branch_there_is_no_pr():
    repository = FakeRepository(pulls={"me:": [PullRequest(3, "release", "me:")]})
    checkout = FakeCheckout(branch="", owner_pushed_to="me")

    assert Comparison.open_pull_request(checkout, repository) is None


def test_two_open_prs_stop_with_their_numbers():
    pulls = [PullRequest(7, "release", "octo:feature"), PullRequest(8, "main", "octo:feature")]

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(FakeCheckout(), FakeRepository(pulls={"octo:feature": pulls}))

    assert str(error.value) == f"several open PRs for feature (#7, #8); {ASK}"


@pytest.mark.parametrize(
    ("head_owner", "pushed_to"),
    [("me", "octo"), ("octo", "me")],
)
def test_a_pr_from_an_owner_the_branch_is_not_pushed_to_stops(head_owner, pushed_to):
    head = f"{head_owner}:feature"
    repository = FakeRepository(pulls={head: [PullRequest(5, "release", head)]})

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(FakeCheckout(owner_pushed_to=pushed_to), repository)

    assert str(error.value) == (
        f"the open PR for feature is #5 from {head}, "
        f"but this branch's pushes would go to {pushed_to}; {ASK}"
    )


def test_a_pr_from_the_owner_the_branch_is_pushed_to_is_used():
    pull_request = PullRequest(9, "release", "Me:feature")
    repository = FakeRepository(pulls={"me:feature": [pull_request]})
    checkout = FakeCheckout(owner_pushed_to="me")

    assert Comparison.open_pull_request(checkout, repository) == pull_request


def test_no_remote_for_the_repository_stops():
    with pytest.raises(DiffError) as error:
        Comparison.find(None, FakeCheckout(remote=None), FakeRepository())

    assert str(error.value) == "no git remote matches octo/app"


@pytest.mark.parametrize(
    ("branch", "notes"),
    [("feature", ["Not reviewed: 2 local commit(s) that the PR's head lacks."]), ("other", [])],
)
def test_local_commits_are_reported_only_on_the_numbered_prs_branch(branch, notes):
    repository = FakeRepository(pulls={"octo:feature": [PullRequest(7, "release", "octo:feature")]})
    checkout = FakeCheckout(branch=branch, commits=2)

    assert Comparison.find(7, checkout, repository).unreviewed(checkout) == notes
