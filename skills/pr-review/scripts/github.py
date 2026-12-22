"""The GitHub queries, made through `gh`, which fills in {owner} and {repo}."""

import json
from dataclasses import dataclass
from urllib.parse import quote

from commands import run


@dataclass(frozen=True)
class GitHubRepository:
    full_name: str
    default_branch: str


@dataclass(frozen=True)
class PullRequest:
    number: int
    base: str
    title: str
    description: str

    @classmethod
    def from_api(cls, data: dict) -> "PullRequest":
        return cls(data["number"], data["base"]["ref"], data["title"], data["body"] or "")


def api(endpoint: str):
    return json.loads(run("gh", "api", endpoint))


def current_repository() -> GitHubRepository:
    data = api("repos/{owner}/{repo}")
    return GitHubRepository(data["full_name"], data["default_branch"])


def pull_request(number: int) -> PullRequest:
    return PullRequest.from_api(api(f"repos/{{owner}}/{{repo}}/pulls/{number}"))


def open_pull_request(owner: str, branch: str) -> PullRequest | None:
    head = quote(f"{owner}:{branch}", safe=":/")
    found = api(f"repos/{{owner}}/{{repo}}/pulls?head={head}&state=open")
    return PullRequest.from_api(found[0]) if found else None
