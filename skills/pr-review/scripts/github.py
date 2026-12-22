from dataclasses import dataclass
from urllib.parse import quote

from commands import Command


@dataclass(frozen=True)
class GitHubRepository:
    full_name: str
    default_branch: str

    @classmethod
    def current(cls) -> "GitHubRepository":
        full_name, default_branch = cls._get("", '"\\(.full_name) \\(.default_branch)"').split()
        return cls(full_name, default_branch)

    @property
    def owner(self) -> str:
        return self.full_name.split("/")[0]

    def pull_base(self, number: int) -> str:
        return self._get(f"/pulls/{number}", ".base.ref")

    def open_pull_base(self, owner: str, branch: str) -> str | None:
        head = quote(f"{owner}:{branch}", safe=":/")
        return self._get(f"/pulls?head={head}&state=open", ".[0].base.ref // empty") or None

    @staticmethod
    def _get(path: str, query: str) -> str:
        # `gh` fills in {owner} and {repo} from the checkout.
        return Command("gh")("api", "repos/{owner}/{repo}" + path, "--jq", query)
