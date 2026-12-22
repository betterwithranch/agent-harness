from dataclasses import dataclass
from urllib.parse import quote

from commands import Command
from pull_request import PullRequest

PULL_REQUEST_FIELDS = r'"\(.number) \(.base.ref)"'


@dataclass(frozen=True)
class GitHubRepository:
    full_name: str
    default_branch: str

    @classmethod
    def current(cls) -> "GitHubRepository":
        full_name, default_branch = cls._get("", r'"\(.full_name) \(.default_branch)"').split()
        return cls(full_name, default_branch)

    @property
    def owner(self) -> str:
        return self.full_name.split("/")[0].lower()

    def pull_request(self, number: int) -> PullRequest:
        return PullRequest.parse(self._get(f"/pulls/{number}", PULL_REQUEST_FIELDS))

    def open_pull_requests(self, owner: str, branch: str) -> list[PullRequest]:
        head = quote(f"{owner}:{branch}", safe=":/")
        lines = self._get(f"/pulls?head={head}&state=open", f".[] | {PULL_REQUEST_FIELDS}")
        return [PullRequest.parse(line) for line in lines.splitlines()]

    @staticmethod
    def _get(path: str, query: str) -> str:
        # `gh` fills in {owner} and {repo} from the checkout.
        return Command("gh")("api", "repos/{owner}/{repo}" + path, "--jq", query)
