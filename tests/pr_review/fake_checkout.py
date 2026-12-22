from dataclasses import dataclass

from checkout import Checkout


@dataclass(frozen=True)
class FakeCheckout(Checkout):
    branch: str = "feature"
    owner_pushed_to: str | None = "octo"
    commits: int = 0
    remote: str | None = "origin"

    def remote_for(self, full_name: str, host: str) -> str | None:
        return self.remote

    def current_branch(self) -> str:
        return self.branch

    def push_owner(self, branch: str, host: str) -> str | None:
        return self.owner_pushed_to

    def possible_push_owners(self, branch: str, host: str) -> set[str]:
        return {"me"}

    def has_uncommitted_changes(self) -> bool:
        return False

    def commit_count(self, revisions: str) -> int:
        return self.commits
