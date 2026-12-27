import shlex
from dataclasses import dataclass

from checkout import Checkout
from diff_error import DiffError
from github_name import UNRECOGNISED_HOSTS
from github_repository import GitHubRepository
from pull_request import PullRequest

ASK_FOR_NUMBER = "ask the user for the PR number to review, then run again with it"
NOT_REVIEWED = "Not reviewed:"


@dataclass(frozen=True)
class Comparison:
    remote: str
    base: str
    number: int | None
    pull_request: PullRequest | None
    repository: GitHubRepository

    @classmethod
    def find(
        cls, number: int | None, checkout: Checkout, repository: GitHubRepository
    ) -> "Comparison":
        # In a fork checkout this is often not origin.
        remote = checkout.remote_for(repository.full_name, repository.host)
        if remote is None:
            raise DiffError(
                f"no git remote matches {repository.full_name} on {repository.host}, "
                f"{UNRECOGNISED_HOSTS}"
            )
        if number is None:
            pull_request = cls.open_pull_request(checkout, repository)
        else:
            pull_request = repository.pull_request(number)
        base = pull_request.base if pull_request else repository.default_branch
        return cls(remote, base, number, pull_request, repository)

    @staticmethod
    def open_pull_request(checkout: Checkout, repository: GitHubRepository) -> PullRequest | None:
        branch = checkout.current_branch()
        owner = checkout.push_owner(branch, repository.host) if branch else None
        # Anyone can have a branch of the same name, so only the pushed-to owner's PR counts.
        if not owner:
            raise DiffError(
                "can't tell where this checkout pushes: it needs a branch whose push remote is "
                f"on {repository.host}, {UNRECOGNISED_HOSTS}; {ASK_FOR_NUMBER}"
            )
        found = repository.open_pull_requests(owner, branch)
        if len(found) > 1:
            numbers = ", ".join(f"#{pull_request.number}" for pull_request in found)
            raise DiffError(f"several open PRs for {branch} ({numbers}); {ASK_FOR_NUMBER}")
        return found[0] if found else None

    def report(self, checkout: Checkout) -> list[str]:
        merged = "" if self.number is None else ", as when the PR is already merged"
        no_files = f"(none: the head adds nothing to the base{merged})"
        # The base branch's name comes from the repository, so quote it for the shell.
        return [
            self._summary,
            *self._fork_notes,
            *self._unreviewed(checkout),
            f"Diff: git diff {shlex.quote(self.revisions)}",
            "Files:",
            *(checkout.changed_files(self.revisions) or [no_files]),
        ]

    @property
    def revisions(self) -> str:
        return f"{self._base_ref}...{self._head_ref}"

    @property
    def refspecs(self) -> list[str]:
        base_refspec = f"+refs/heads/{self.base}:refs/remotes/{self._base_ref}"
        if not self.pull_request:
            return [base_refspec]
        return [
            base_refspec,
            f"+refs/pull/{self.pull_request.number}/head:{self._pull_request_ref}",
        ]

    @property
    def _summary(self) -> str:
        pull_request = self.pull_request
        if pull_request:
            return f"PR: #{pull_request.number} ({pull_request.head} into {pull_request.base})"
        return (
            f"PR: none found for the current branch, so the base is {self.base}. "
            "If it has one, run again with its number."
        )

    @property
    def _fork_notes(self) -> list[str]:
        repository = self.repository
        if not repository.parent:
            return []
        return [
            (
                f"Note: `gh` picked {repository.full_name}, a fork of {repository.parent}, "
                "so PRs and the default branch come from the fork."
            )
        ]

    def _unreviewed(self, checkout: Checkout) -> list[str]:
        notes = []
        if checkout.has_uncommitted_changes():
            notes.append(f"{NOT_REVIEWED} uncommitted changes in this checkout.")
        pull_request = self.pull_request
        if not pull_request:
            return notes
        if self.number is None:
            revisions = f"HEAD..{self._pull_request_ref}"
            missing = "on the PR's head that HEAD lacks"
        # A numbered PR is read from GitHub, which lacks whatever wasn't pushed.
        elif checkout.current_branch() == pull_request.head_branch:
            revisions = f"{self._pull_request_ref}..HEAD"
            missing = "on HEAD that the PR's head lacks"
        else:
            return notes
        if count := checkout.commit_count(revisions):
            notes.append(f"{NOT_REVIEWED} {count} commit(s) {missing}.")
        return notes

    @property
    def _base_ref(self) -> str:
        return f"{self.remote}/{self.base}"

    @property
    def _head_ref(self) -> str:
        return "HEAD" if self.number is None else self._pull_request_ref

    @property
    def _pull_request_ref(self) -> str:
        # Outside refs/remotes, where a remote branch named `pr` would block the path.
        return f"refs/pr-review/{self.pull_request.number}"
