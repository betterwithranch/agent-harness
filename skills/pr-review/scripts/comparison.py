from dataclasses import dataclass

from checkout import Checkout
from errors import DiffError
from github import GitHubRepository
from pull_request import PullRequest


@dataclass(frozen=True)
class Comparison:
    remote: str
    base: str
    number: int | None
    pull_request: PullRequest | None

    @classmethod
    def find(cls, number: int | None, checkout: Checkout) -> "Comparison":
        repository = GitHubRepository.current()
        # In a fork checkout this is often not origin.
        remote = checkout.remote_for(repository.full_name)
        if remote is None:
            raise DiffError(f"no git remote matches {repository.full_name}")
        if number is None:
            pull_request = cls._open_pull_request(checkout, repository)
        else:
            pull_request = repository.pull_request(number)
        base = pull_request.base if pull_request else repository.default_branch
        return cls(remote, base, number, pull_request)

    @staticmethod
    def _open_pull_request(checkout: Checkout, repository: GitHubRepository) -> PullRequest | None:
        branch = checkout.current_branch()
        if not branch:
            return None
        # Git config doesn't reliably say where a branch was pushed, so ask about every owner.
        owners = {repository.owner} | checkout.possible_push_owners(branch)
        found = {
            pull_request
            for owner in owners
            for pull_request in repository.open_pull_requests(owner, branch)
        }
        if len(found) > 1:
            numbers = ", ".join(f"#{number}" for number in sorted(pr.number for pr in found))
            raise DiffError(f"several open PRs for {branch} ({numbers}); run again with a number")
        return next(iter(found), None)

    @property
    def revisions(self) -> str:
        return f"{self._base_ref}...{self._head_ref}"

    @property
    def refspecs(self) -> list[str]:
        refspecs = [f"+refs/heads/{self.base}:refs/remotes/{self._base_ref}"]
        if self._head_ref != "HEAD":
            refspecs.append(f"+refs/pull/{self.number}/head:refs/remotes/{self._head_ref}")
        return refspecs

    @property
    def summary(self) -> str:
        pull_request = self.pull_request
        if pull_request:
            return f"PR: #{pull_request.number} ({pull_request.head} into {pull_request.base})"
        return (
            f"PR: none found for the current branch, so the base is {self.base}. "
            "If it has one, run again with its number."
        )

    @property
    def _base_ref(self) -> str:
        return f"{self.remote}/{self.base}"

    @property
    def _head_ref(self) -> str:
        return "HEAD" if self.number is None else f"{self.remote}/pr/{self.number}"
