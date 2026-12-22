from dataclasses import dataclass

from checkout import Checkout
from commands import CommandError
from github import GitHubRepository


@dataclass(frozen=True)
class Comparison:
    remote: str
    base: str
    number: int | None

    @classmethod
    def find(cls, number: int | None, checkout: Checkout) -> "Comparison":
        repository = GitHubRepository.current()
        # In a fork checkout this is often not origin.
        remote = checkout.remote_for(repository.full_name)
        if remote is None:
            raise CommandError(f"no git remote matches {repository.full_name}")
        if number is None:
            base = cls._current_branch_base(checkout, repository)
        else:
            base = repository.pull_base(number)
        return cls(remote, base, number)

    @staticmethod
    def _current_branch_base(checkout: Checkout, repository: GitHubRepository) -> str:
        branch = checkout.current_branch()
        if not branch:
            return repository.default_branch
        owner = checkout.push_owner(branch) or repository.owner
        # The branch may have been pushed under its upstream's name.
        names = [branch, checkout.upstream_branch(branch)]
        for name in names:
            if name and name != repository.default_branch:
                base = repository.open_pull_base(owner, name)
                if base:
                    return base
        return repository.default_branch

    @property
    def revisions(self) -> str:
        return f"{self._base_ref}...{self._head_ref}"

    @property
    def refspecs(self) -> list[str]:
        refspecs = [f"+refs/heads/{self.base}:refs/remotes/{self._base_ref}"]
        if self.number is not None:
            refspecs.append(f"+refs/pull/{self.number}/head:refs/remotes/{self._head_ref}")
        return refspecs

    @property
    def _base_ref(self) -> str:
        return f"{self.remote}/{self.base}"

    @property
    def _head_ref(self) -> str:
        return "HEAD" if self.number is None else f"{self.remote}/pr/{self.number}"
