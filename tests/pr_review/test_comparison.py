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
def test_it_stops_when_it_cant_tell_where_the_checkout_pushes(branch, owner):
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


def test_no_remote_for_the_repository_stops():
    with pytest.raises(DiffError) as error:
        Comparison.find(None, FakeCheckout(remote=None), FakeRepository())

    assert str(error.value) == f"no git remote matches octo/app on github.com, {UNRECOGNISED}"


def test_the_report_without_a_pr_lists_uncommitted_changes_as_not_reviewed():
    checkout = FakeCheckout(uncommitted=True, files=("first",))
    repository = FakeRepository(default_branch="a;b")

    assert Comparison.find(None, checkout, repository).report(checkout) == [
        (
            "PR: none found for the current branch, so the base is a;b. "
            "If it has one, run again with its number."
        ),
        "Not reviewed: uncommitted changes in this checkout.",
        "Diff: git diff 'origin/a;b...HEAD'",
        "Files:",
        "first",
    ]


def test_a_numbered_report_counts_the_commits_the_prs_head_lacks():
    repository = FakeRepository(pulls={"octo:topic": [PullRequest(7, "release", "octo:topic")]})
    checkout = FakeCheckout(commits=2)

    report = Comparison.find(7, checkout, repository).report(checkout)

    assert report[1] == "Not reviewed: 2 commit(s) on HEAD that the PR's head lacks."
    assert report[-1] == (
        "(none: the head adds nothing to the base, as when the PR is already merged)"
    )


def test_without_a_number_no_files_is_not_put_down_to_a_merge():
    checkout = FakeCheckout()
    comparison = Comparison.find(None, checkout, FakeRepository())

    assert comparison.report(checkout)[-1] == "(none: the head adds nothing to the base)"


def test_the_report_of_a_fork_names_its_parent():
    checkout = FakeCheckout()
    comparison = Comparison.find(None, checkout, FakeRepository(parent="up/app"))

    assert comparison.report(checkout)[1] == (
        "Note: `gh` picked octo/app, a fork of up/app, "
        "so PRs and the default branch come from the fork."
    )


def test_a_numbered_prs_base_and_head_refspecs_are_forced():
    repository = FakeRepository(pulls={"octo:topic": [PullRequest(7, "release", "octo:topic")]})

    assert Comparison.find(7, FakeCheckout(), repository).refspecs == [
        "+refs/heads/release:refs/remotes/origin/release",
        "+refs/pull/7/head:refs/pr-review/7",
    ]
