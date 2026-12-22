from dataclasses import dataclass

from checkout import Checkout
from errors import DiffError
from github import GitHubRepository
from pull_request import PullRequest

ASK_FOR_NUMBER = "ask the user for the PR number to review, then run again with it"
NOT_REVIEWED = "Not reviewed:"


@dataclass(frozen=True)
class Comparison:
    remote: str
    base: str
    number: int | None
    pull_request: PullRequest | None

    @classmethod
    def find(
        cls, number: int | None, checkout: Checkout, repository: GitHubRepository
    ) -> "Comparison":
        # In a fork checkout this is often not origin.
        remote = checkout.remote_for(repository.full_name, repository.host)
        if remote is None:
            raise DiffError(f"no git remote matches {repository.full_name}")
        if number is None:
            pull_request = cls.open_pull_request(checkout, repository)
        else:
            pull_request = repository.pull_request(number)
        base = pull_request.base if pull_request else repository.default_branch
        return cls(remote, base, number, pull_request)

    @staticmethod
    def open_pull_request(checkout: Checkout, repository: GitHubRepository) -> PullRequest | None:
        branch = checkout.current_branch()
        if not branch:
            return None
        # Git config doesn't reliably say where a branch was pushed, so ask about every owner.
        owners = {repository.owner} | checkout.possible_push_owners(branch, repository.host)
        found = {
            pull_request
            for owner in owners
            for pull_request in repository.open_pull_requests(owner, branch)
        }
        if len(found) > 1:
            numbers = ", ".join(f"#{number}" for number in sorted(pr.number for pr in found))
            raise DiffError(f"several open PRs for {branch} ({numbers}); {ASK_FOR_NUMBER}")
        pull_request = next(iter(found), None)
        # Anyone can have a branch of the same name, so another owner's PR may be unrelated.
        owner = checkout.push_owner(branch, repository.host) or repository.owner
        if pull_request and pull_request.head_owner != owner:
            raise DiffError(
                f"the open PR for {branch} is #{pull_request.number} from {pull_request.head}, "
                f"but this branch's pushes would go to {owner}; {ASK_FOR_NUMBER}"
            )
        return pull_request

    def unreviewed(self, checkout: Checkout) -> list[str]:
        notes = []
        if checkout.has_uncommitted_changes():
            notes.append(f"{NOT_REVIEWED} uncommitted changes in this checkout.")
        head_ref, head_refspecs = self._head
        pull_request = self.pull_request
        # A numbered PR is read from GitHub, which lacks whatever wasn't pushed.
        if head_refspecs and pull_request and checkout.current_branch() == pull_request.head_branch:
            count = checkout.commit_count(f"{head_ref}..HEAD")
            if count:
                notes.append(f"{NOT_REVIEWED} {count} local commit(s) that the PR's head lacks.")
        return notes

    @property
    def revisions(self) -> str:
        head_ref, _ = self._head
        return f"{self._base_ref}...{head_ref}"

    @property
    def refspecs(self) -> list[str]:
        _, head_refspecs = self._head
        return [f"+refs/heads/{self.base}:refs/remotes/{self._base_ref}", *head_refspecs]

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
    def _head(self) -> tuple[str, list[str]]:
        if self.number is None:
            return "HEAD", []
        # Outside refs/remotes, where a remote branch named `pr` would block the path.
        ref = f"refs/pr-review/{self.number}"
        return ref, [f"+refs/pull/{self.number}/head:{ref}"]
