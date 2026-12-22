import pytest
from comparison import Comparison
from errors import DiffError
from fake_checkout import FakeCheckout
from fake_repository import FakeRepository
from pull_request import PullRequest


def test_two_open_prs_stop_with_their_numbers():
    pulls = [PullRequest(7, "release", "octo:feature"), PullRequest(8, "main", "octo:feature")]

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(FakeCheckout(), FakeRepository({"octo:feature": pulls}))

    assert str(error.value) == "several open PRs for feature (#7, #8); run again with a number"


def test_a_pr_from_an_owner_no_push_setting_names_stops():
    repository = FakeRepository({"me:feature": [PullRequest(5, "release", "me:feature")]})

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(FakeCheckout(), repository)

    assert str(error.value) == (
        "the open PR for feature is #5 from me:feature, and no push setting says this branch "
        "is pushed there; if that is the PR to review, as with your own fork, run again with "
        "its number"
    )


def test_a_pr_from_the_owner_the_branch_is_pushed_to_is_used():
    pull_request = PullRequest(9, "release", "Me:feature")
    repository = FakeRepository({"me:feature": [pull_request]})
    checkout = FakeCheckout(owner_pushed_to="me")

    assert Comparison.open_pull_request(checkout, repository) == pull_request
