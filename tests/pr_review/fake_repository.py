from dataclasses import dataclass, field

from pull_request import PullRequest


@dataclass(frozen=True)
class FakeRepository:
    pulls: dict[str, list[PullRequest]] = field(default_factory=dict)
    owner: str = "octo"

    def open_pull_requests(self, owner: str, branch: str) -> list[PullRequest]:
        return self.pulls.get(f"{owner}:{branch}", [])
