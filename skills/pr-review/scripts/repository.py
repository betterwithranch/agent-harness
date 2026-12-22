"""The git operations on the checkout being reviewed."""

import re
from dataclasses import dataclass

from commands import CommandError, run


@dataclass(frozen=True)
class PushDestination:
    owner: str
    branch: str


def git(*args: str) -> str:
    return run("git", *args)


def git_or_none(*args: str) -> str | None:
    """For a setting or ref that may not exist."""
    try:
        return git(*args) or None
    except CommandError:
        return None


def owner_and_name(url: str) -> str:
    """The `owner/name` a remote URL ends in, lower-cased because GitHub ignores case."""
    parts = re.split(r"[/:]", url.rstrip("/").removesuffix(".git"))
    return "/".join(parts[-2:]).lower()


def remotes() -> list[str]:
    return git("remote").split()


def remote_for(full_name: str) -> str | None:
    """The remote for a GitHub repository, which in a fork may not be origin."""
    for remote in remotes():
        if owner_and_name(git("remote", "get-url", remote)) == full_name.lower():
            return remote
    return None


def push_destination() -> PushDestination | None:
    """Where the current branch is pushed, or None when HEAD is detached."""
    branch = git_or_none("branch", "--show-current")
    if not branch:
        return None
    remote = (
        git_or_none("config", f"branch.{branch}.pushRemote")
        or git_or_none("config", "remote.pushDefault")
        or git_or_none("config", f"branch.{branch}.remote")
        or "origin"
    )
    pushed_ref = git_or_none("rev-parse", "--abbrev-ref", f"{branch}@{{push}}")
    if pushed_ref:
        branch = pushed_ref.removeprefix(f"{remote}/")
    url = git("remote", "get-url", "--push", remote)
    return PushDestination(owner_and_name(url).split("/")[0], branch)


def default_branch(remote: str) -> str:
    """Ask the remote itself, for when GitHub can't be queried."""
    listing = git("ls-remote", "--symref", remote, "HEAD")
    match = re.match(r"ref: refs/heads/(\S+)\s+HEAD", listing)
    if not match:
        raise CommandError(f"can't tell the default branch of {remote}")
    return match.group(1)


def fetch(remote: str, refspecs: list[str]) -> None:
    # A shallow clone has no merge base until its history is fetched.
    shallow = git("rev-parse", "--is-shallow-repository") == "true"
    git("fetch", *(["--unshallow"] if shallow else []), remote, *refspecs)


def has_ref(ref: str) -> bool:
    return git_or_none("rev-parse", "--verify", ref) is not None


def changed_files(revisions: str) -> list[str]:
    return git("-c", "core.quotepath=off", "diff", "--name-only", revisions).splitlines()
