"""Decide what a review compares, and fetch it."""

from dataclasses import dataclass

import github
import repository
from commands import CommandError


@dataclass(frozen=True)
class Target:
    remote: str
    base: str
    number: int | None
    pull_request: github.PullRequest | None

    @property
    def base_ref(self) -> str:
        return f"{self.remote}/{self.base}"

    @property
    def head_ref(self) -> str:
        return "HEAD" if self.number is None else f"{self.remote}/pr/{self.number}"

    @property
    def revisions(self) -> str:
        return f"{self.base_ref}...{self.head_ref}"

    @property
    def refspecs(self) -> list[str]:
        refspecs = [f"+refs/heads/{self.base}:refs/remotes/{self.base_ref}"]
        if self.number is not None:
            refspecs.append(f"+refs/pull/{self.number}/head:refs/remotes/{self.head_ref}")
        return refspecs


def find_target(number: int | None, warnings: list[str]) -> Target:
    try:
        github_repository = github.current_repository()
        pull_request = find_pull_request(number)
    except CommandError as error:
        if number is not None:
            raise
        return target_without_github(error, warnings)
    remote = choose_remote(github_repository.full_name, warnings)
    base = pull_request.base if pull_request else github_repository.default_branch
    return Target(remote, base, number, pull_request)


def find_pull_request(number: int | None) -> github.PullRequest | None:
    if number is not None:
        return github.pull_request(number)
    destination = repository.push_destination()
    if destination is None:
        return None
    return github.open_pull_request(destination.owner, destination.branch)


def choose_remote(full_name: str, warnings: list[str]) -> str:
    remote = repository.remote_for(full_name)
    if remote:
        return remote
    remotes = repository.remotes()
    if len(remotes) != 1:
        raise CommandError(f"no git remote matches {full_name} (remotes: {', '.join(remotes)})")
    warnings.append(f"no remote URL matches {full_name}; used {remotes[0]}")
    return remotes[0]


def target_without_github(error: CommandError, warnings: list[str]) -> Target:
    remotes = repository.remotes()
    if not remotes:
        raise CommandError("the repository has no git remote")
    remote = "origin" if "origin" in remotes else remotes[0]
    warnings.append(
        f"GitHub could not be queried, so the base is {remote}'s default branch and "
        f"any open PR was not looked up. {error}"
    )
    return Target(remote, repository.default_branch(remote), None, None)


def fetch(target: Target, warnings: list[str]) -> None:
    try:
        repository.fetch(target.remote, target.refspecs)
    except CommandError as error:
        # A base fetched earlier still gives a diff; a PR head has to be current.
        if target.number is not None or not repository.has_ref(target.base_ref):
            raise
        warnings.append(f"the fetch failed, so {target.base_ref} may be out of date. {error}")
