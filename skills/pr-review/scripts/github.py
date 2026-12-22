from dataclasses import dataclass
from urllib.parse import quote, urlsplit

from commands import Command
from pull_request import PullRequest


@dataclass(frozen=True)
class GitHubRepository:
    full_name: str
    default_branch: str
    host: str
    parent: str = ""

    @classmethod
    def current(cls) -> "GitHubRepository":
        query = r'"\(.full_name) \(.default_branch) \(.html_url) \(.parent.full_name // "")"'
        # Only a fork has a parent.
        full_name, default_branch, url, *parent = cls._get("", query).split()
        return cls(full_name, default_branch, urlsplit(url).netloc, "".join(parent))

    def pull_request(self, number: int) -> PullRequest:
        return PullRequest.parse(self._get(f"/pulls/{number}", PullRequest.JQ_FIELDS))

    def open_pull_requests(self, owner: str, branch: str) -> list[PullRequest]:
        head = quote(f"{owner}:{branch}", safe=":/")
        lines = self._get(f"/pulls?head={head}&state=open", f".[] | {PullRequest.JQ_FIELDS}")
        return [PullRequest.parse(line) for line in lines.splitlines()]

    @staticmethod
    def _get(path: str, query: str) -> str:
        # `gh` fills in {owner} and {repo} from the checkout.
        return Command("gh")("api", "repos/{owner}/{repo}" + path, "--jq", query)
