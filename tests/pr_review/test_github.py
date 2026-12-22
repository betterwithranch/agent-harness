from github import GitHubRepository
from pull_request import PullRequest


def test_a_forks_parent_is_read(github):
    github.is_fork_of("up/app")

    assert GitHubRepository.current() == GitHubRepository(
        "octo/app", "main", "github.com", "up/app"
    )


def test_the_branch_name_is_url_quoted_when_asking_for_open_pull_requests(github):
    github.has_open_pulls("octo:fix%231", (7, "main"))

    pulls = GitHubRepository.current().open_pull_requests("octo", "fix#1")

    assert pulls == [PullRequest(7, "main", "octo:fix%231")]
