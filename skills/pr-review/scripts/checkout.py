import re

from commands import Command
from github_name import fold_case, repository_name


class Checkout:
    def __init__(self) -> None:
        self._git = Command("git")

    def current_branch(self) -> str:
        return self._git("branch", "--show-current")

    def remote_for(self, full_name: str, host: str) -> str | None:
        for remote, url, use in self._remote_urls():
            if use == "fetch" and repository_name(url, host) == fold_case(full_name):
                return remote
        return None

    def push_owner(self, branch: str, host: str) -> str | None:
        push_urls = {name: url for name, url, use in self._remote_urls() if use == "push"}
        remote = self._push_remote(branch) or "origin"
        # `gh pr checkout` can configure a URL where a remote's name usually is.
        return self._owner(push_urls.get(remote, remote), host)

    def possible_push_owners(self, branch: str, host: str) -> set[str]:
        owners = {self._owner(url, host) for _, url, _ in self._remote_urls()}
        owners.add(self.push_owner(branch, host))
        return {owner for owner in owners if owner}

    def has_uncommitted_changes(self) -> bool:
        return bool(self._git("status", "--porcelain"))

    def commit_count(self, revisions: str) -> int:
        return int(self._git("rev-list", "--count", revisions))

    def fetch(self, remote: str, refspecs: list[str]) -> None:
        # A shallow clone has no merge base until its history is fetched.
        shallow = self._git("rev-parse", "--is-shallow-repository") == "true"
        self._git("fetch", *(["--unshallow"] if shallow else []), remote, *refspecs)

    def changed_files(self, revisions: str) -> list[str]:
        output = self._git("-c", "core.quotepath=off", "diff", "--name-only", revisions)
        return output.splitlines()

    @staticmethod
    def _owner(url: str, host: str) -> str | None:
        name = repository_name(url, host)
        return name.split("/")[0] if name else None

    def _push_remote(self, branch: str) -> str:
        return self._git("for-each-ref", "--format=%(push:remotename)", f"refs/heads/{branch}")

    def _remote_urls(self) -> list[tuple[str, str, str]]:
        # Unlike `remote get-url`, this also reads a remote defined in global config.
        # A remote with no URL has no `(fetch)` or `(push)`, and a partial clone adds a filter.
        listing = self._git("remote", "-v")
        return re.findall(r"^(\S+)\t(.*) \((fetch|push)\)", listing, re.MULTILINE)
