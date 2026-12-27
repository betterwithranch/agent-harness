from unittest.mock import Mock

import pytest
from checkout import Checkout
from comparison import Comparison
from diff_error import DiffError
from github_repository import GitHubRepository
from pull_request import PullRequest

ASK = "ask the user for the PR number to review, then run again with it"
UNRECOGNISED_HOSTS = "where SSH host aliases and ssh.github.com aren't recognised"


@pytest.fixture
def checkout():
    checkout = Mock(spec=Checkout)
    checkout.remote_for.return_value = "origin"
    checkout.current_branch.return_value = "feature"
    checkout.push_owner.return_value = "octo"
    checkout.has_uncommitted_changes.return_value = False
    checkout.commit_count.return_value = 0
    checkout.changed_files.return_value = []
    return checkout


@pytest.fixture
def repository():
    repository = Mock(
        spec=GitHubRepository,
        full_name="octo/app",
        default_branch="main",
        host="github.com",
    )
    repository.parent = ""
    repository.open_pull_requests.return_value = []
    return repository


def test_the_open_pr_supplies_the_base(checkout, repository):
    repository.open_pull_requests.return_value = [PullRequest(7, "release", "octo:feature")]

    comparison = Comparison.find(None, checkout, repository)

    assert comparison.report(checkout)[0] == "PR: #7 (octo:feature into release)"
    assert comparison.revisions == "origin/release...HEAD"


def test_looks_for_an_open_pr_only_from_the_pushed_to_owner(checkout, repository):
    checkout.push_owner.return_value = "me"

    assert Comparison.open_pull_request(checkout, repository) is None
    repository.open_pull_requests.assert_called_once_with("me", "feature")


@pytest.mark.parametrize(("branch", "owner"), [("", "octo"), ("feature", None)])
def test_it_stops_when_it_cant_tell_where_the_checkout_pushes(checkout, repository, branch, owner):
    checkout.current_branch.return_value = branch
    checkout.push_owner.return_value = owner

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(checkout, repository)

    assert str(error.value) == (
        "can't tell where this checkout pushes: it needs a branch whose push remote is on "
        f"github.com, {UNRECOGNISED_HOSTS}; {ASK}"
    )


def test_two_open_prs_stop_with_their_numbers(checkout, repository):
    repository.open_pull_requests.return_value = [
        PullRequest(7, "release", "octo:feature"),
        PullRequest(8, "main", "octo:feature"),
    ]

    with pytest.raises(DiffError) as error:
        Comparison.open_pull_request(checkout, repository)

    assert str(error.value) == f"several open PRs for feature (#7, #8); {ASK}"


def test_no_remote_for_the_repository_stops(checkout, repository):
    checkout.remote_for.return_value = None

    with pytest.raises(DiffError) as error:
        Comparison.find(None, checkout, repository)

    assert str(error.value) == f"no git remote matches octo/app on github.com, {UNRECOGNISED_HOSTS}"


def test_the_report_without_a_pr_lists_uncommitted_changes_as_not_reviewed(checkout, repository):
    checkout.has_uncommitted_changes.return_value = True
    checkout.changed_files.return_value = ["first"]
    repository.default_branch = "a;b"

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


def test_a_numbered_report_counts_the_commits_the_prs_head_lacks(checkout, repository):
    repository.pull_request.return_value = PullRequest(7, "release", "octo:feature")
    checkout.commit_count.return_value = 2

    report = Comparison.find(7, checkout, repository).report(checkout)

    assert report[1] == "Not reviewed: 2 commit(s) on HEAD that the PR's head lacks."
    assert report[-1] == (
        "(none: the head adds nothing to the base, as when the PR is already merged)"
    )


def test_a_numbered_report_from_another_branch_counts_no_commits(checkout, repository):
    repository.pull_request.return_value = PullRequest(7, "release", "octo:topic")
    checkout.commit_count.return_value = 2

    report = Comparison.find(7, checkout, repository).report(checkout)

    assert not any(line.startswith("Not reviewed") for line in report)


def test_a_checkout_behind_its_open_prs_head_is_noted(checkout, repository):
    repository.open_pull_requests.return_value = [PullRequest(7, "release", "octo:feature")]
    checkout.commit_count.return_value = 2
    comparison = Comparison.find(None, checkout, repository)

    assert comparison.refspecs[-1] == "+refs/pull/7/head:refs/pr-review/7"
    assert comparison.report(checkout)[1] == (
        "Not reviewed: 2 commit(s) on the PR's head that HEAD lacks."
    )
    checkout.commit_count.assert_called_once_with("HEAD..refs/pr-review/7")


def test_without_a_number_no_files_is_not_put_down_to_a_merge(checkout, repository):
    comparison = Comparison.find(None, checkout, repository)

    assert comparison.report(checkout)[-1] == "(none: the head adds nothing to the base)"


def test_the_report_of_a_fork_names_its_parent(checkout, repository):
    repository.parent = "up/app"
    comparison = Comparison.find(None, checkout, repository)

    assert comparison.report(checkout)[1] == (
        "Note: `gh` picked octo/app, a fork of up/app, "
        "so PRs and the default branch come from the fork."
    )


def test_a_numbered_prs_base_and_head_refspecs_are_forced(checkout, repository):
    repository.pull_request.return_value = PullRequest(7, "release", "octo:topic")

    assert Comparison.find(7, checkout, repository).refspecs == [
        "+refs/heads/release:refs/remotes/origin/release",
        "+refs/pull/7/head:refs/pr-review/7",
    ]
