import re

from commands import Command
from github_name import fold_case


class Checkout:
    def __init__(self) -> None:
        self._git = Command("git")

    @staticmethod
    def full_name_of(url: str) -> str:
        parts = re.split(r"[/:]", url.rstrip("/").removesuffix(".git"))
        return fold_case("/".join(parts[-2:]))

    @classmethod
    def owner_of(cls, url: str) -> str:
        return cls.full_name_of(url).split("/")[0]

    def current_branch(self) -> str:
        return self._git("branch", "--show-current")

    def remote_for(self, full_name: str) -> str | None:
        for remote in self._remotes():
            # Unlike `remote get-url`, this also reads a remote defined in global config.
            url = self._git("ls-remote", "--get-url", remote)
            if self.full_name_of(url) == self.full_name_of(full_name):
                return remote
        return None

    def push_owner(self, branch: str) -> str | None:
        push_urls = {name: url for name, url, use in self._remote_urls() if use == "(push)"}
        # "." pushes to the checkout itself, which has no owner.
        remote = self._push_remote(branch) or ("origin" if "origin" in push_urls else ".")
        if remote == ".":
            return None
        # `gh pr checkout` can configure a URL where a remote's name usually is.
        return self.owner_of(push_urls.get(remote, remote))

    def possible_push_owners(self, branch: str) -> set[str]:
        owners = {self.owner_of(url) for _, url, _ in self._remote_urls()}
        push_owner = self.push_owner(branch)
        return owners | {push_owner} if push_owner else owners

    def fetch(self, remote: str, refspecs: list[str]) -> None:
        # A shallow clone has no merge base until its history is fetched.
        shallow = self._git("rev-parse", "--is-shallow-repository") == "true"
        self._git("fetch", *(["--unshallow"] if shallow else []), remote, *refspecs)

    def changed_files(self, revisions: str) -> list[str]:
        output = self._git("-c", "core.quotepath=off", "diff", "--name-only", revisions)
        return output.splitlines()

    def _remotes(self) -> list[str]:
        return self._git("remote").split()

    def _push_remote(self, branch: str) -> str:
        return self._git("for-each-ref", "--format=%(push:remotename)", f"refs/heads/{branch}")

    def _remote_urls(self) -> list[tuple[str, str, str]]:
        urls = []
        for line in self._git("remote", "-v").splitlines():
            # A remote configured with no URL is listed without one.
            if line.endswith(")"):
                name, rest = line.split("\t")
                url, use = rest.rsplit(" ", 1)
                urls.append((name, url, use))
        return urls
