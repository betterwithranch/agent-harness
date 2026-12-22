from dataclasses import dataclass


@dataclass(frozen=True)
class FakeCheckout:
    branch: str = "feature"
    owner_pushed_to: str | None = "octo"

    def current_branch(self) -> str:
        return self.branch

    def push_owner(self, branch: str) -> str | None:
        return self.owner_pushed_to

    def possible_push_owners(self, branch: str) -> set[str]:
        return {"octo", "me"}
