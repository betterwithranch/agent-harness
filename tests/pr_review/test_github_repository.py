import subprocess
from unittest.mock import Mock

import pytest
from github_repository import GitHubRepository
from pull_request import PullRequest

REPOSITORY = GitHubRepository("octo/app", "main", "github.com")


@pytest.fixture
def run_gh(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    return run


def gh_output(stdout):
    return subprocess.CompletedProcess("gh", 0, stdout=stdout)


@pytest.mark.parametrize(
    ("output", "parent"),
    [
        ("octo/app main https://github.com/octo/app \n", ""),
        ("octo/app main https://github.com/octo/app up/app\n", "up/app"),
    ],
    ids=["not a fork", "a fork"],
)
def test_reads_the_checkouts_repository(run_gh, output, parent):
    run_gh.return_value = gh_output(output)

    assert GitHubRepository.current() == GitHubRepository("octo/app", "main", "github.com", parent)
    assert run_gh.call_args.args[0] == [
        "gh",
        "api",
        "repos/{owner}/{repo}",
        "--jq",
        r'"\(.full_name) \(.default_branch) \(.html_url) \(.parent.full_name // "")"',
    ]


def test_reads_a_pull_request_by_number(run_gh):
    run_gh.return_value = gh_output("7 main octo:feature\n")

    assert REPOSITORY.pull_request(7) == PullRequest(7, "main", "octo:feature")
    assert run_gh.call_args.args[0] == [
        "gh",
        "api",
        "repos/{owner}/{repo}/pulls/7",
        "--jq",
        r'"\(.number) \(.base.ref) \(.head.label)"',
    ]


def test_asks_for_open_pull_requests_with_the_branch_name_url_quoted(run_gh):
    run_gh.return_value = gh_output("7 main octo:fix#1\n8 release octo:fix#1\n")

    assert REPOSITORY.open_pull_requests("octo", "fix#1") == [
        PullRequest(7, "main", "octo:fix#1"),
        PullRequest(8, "release", "octo:fix#1"),
    ]
    assert run_gh.call_args.args[0][2] == (
        "repos/{owner}/{repo}/pulls?head=octo:fix%231&state=open"
    )
