import re

from commands import Command


class Checkout:
    def __init__(self) -> None:
        self._git = Command("git")

    @staticmethod
    def full_name_of(url: str) -> str:
        parts = re.split(r"[/:]", url.rstrip("/").removesuffix(".git"))
        # GitHub ignores case in owner and repository names.
        return "/".join(parts[-2:]).lower()

    def current_branch(self) -> str:
        return self._git("branch", "--show-current")

    def remote_for(self, full_name: str) -> str | None:
        for remote in self._remotes():
            url = self._git("remote", "get-url", remote)
            if self.full_name_of(url) == full_name.lower():
                return remote
        return None

    def push_owner(self, branch: str) -> str | None:
        remote = self._ref_field(branch, "push:remotename") or "origin"
        # "." pushes to the checkout itself, which has no owner.
        if remote == ".":
            return None
        # A push remote can be a URL instead of the name of a remote.
        is_name = remote in self._remotes()
        url = self._git("remote", "get-url", "--push", remote) if is_name else remote
        return self.full_name_of(url).split("/")[0]

    def upstream_branch(self, branch: str) -> str:
        return self._ref_field(branch, "upstream:remoteref").removeprefix("refs/heads/")

    def fetch(self, remote: str, refspecs: list[str]) -> None:
        # A shallow clone has no merge base until its history is fetched.
        shallow = self._git("rev-parse", "--is-shallow-repository") == "true"
        self._git("fetch", *(["--unshallow"] if shallow else []), remote, *refspecs)

    def changed_files(self, revisions: str) -> list[str]:
        output = self._git("-c", "core.quotepath=off", "diff", "--name-only", revisions)
        return output.splitlines()

    def _remotes(self) -> list[str]:
        return self._git("remote").split()

    def _ref_field(self, branch: str, field: str) -> str:
        return self._git("for-each-ref", f"--format=%({field})", f"refs/heads/{branch}")
