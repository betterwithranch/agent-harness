from dataclasses import dataclass, field

from github import GitHubRepository
from pull_request import PullRequest


@dataclass(frozen=True)
class FakeRepository(GitHubRepository):
    full_name: str = "octo/app"
    default_branch: str = "main"
    host: str = "github.com"
    parent: str = ""
    pulls: dict[str, list[PullRequest]] = field(default_factory=dict)

    def pull_request(self, number: int) -> PullRequest:
        (found,) = (pr for pulls in self.pulls.values() for pr in pulls if pr.number == number)
        return found

    def open_pull_requests(self, owner: str, branch: str) -> list[PullRequest]:
        return self.pulls.get(f"{owner}:{branch}", [])
