from dataclasses import dataclass

from checkout import Checkout


@dataclass(frozen=True)
class FakeCheckout(Checkout):
    branch: str = "feature"
    owner_pushed_to: str | None = "octo"
    commits: int = 0
    uncommitted: bool = False
    files: tuple[str, ...] = ()
    remote: str | None = "origin"

    def remote_for(self, full_name: str, host: str) -> str | None:
        return self.remote

    def current_branch(self) -> str:
        return self.branch

    def push_owner(self, branch: str, host: str) -> str | None:
        return self.owner_pushed_to

    def has_uncommitted_changes(self) -> bool:
        return self.uncommitted

    def commit_count(self, revisions: str) -> int:
        return self.commits

    def changed_files(self, revisions: str) -> list[str]:
        return list(self.files)
