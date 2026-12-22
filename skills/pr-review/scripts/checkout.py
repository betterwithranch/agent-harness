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

    def possible_push_owners(self, branch: str) -> set[str]:
        lines = self._git("remote", "-v").splitlines()
        # A remote configured with no URL is listed without one.
        urls = [line.split("\t")[1].rsplit(" ", 1)[0] for line in lines if "\t" in line]
        push_remote = self._git(
            "for-each-ref", "--format=%(push:remotename)", f"refs/heads/{branch}"
        )
        # `gh pr checkout` can configure a URL where a remote's name usually is.
        if push_remote not in ["", ".", *self._remotes()]:
            urls.append(push_remote)
        return {self.owner_of(url) for url in urls}

    def fetch(self, remote: str, refspecs: list[str]) -> None:
        # A shallow clone has no merge base until its history is fetched.
        shallow = self._git("rev-parse", "--is-shallow-repository") == "true"
        self._git("fetch", *(["--unshallow"] if shallow else []), remote, *refspecs)

    def changed_files(self, revisions: str) -> list[str]:
        output = self._git("-c", "core.quotepath=off", "diff", "--name-only", revisions)
        return output.splitlines()

    def _remotes(self) -> list[str]:
        return self._git("remote").split()
