import subprocess
from collections.abc import Iterable
from dataclasses import dataclass


def _is_ref_deletion(local_sha: str) -> bool:
    return not local_sha.strip("0")


def _list_revisions(git_arguments: list[str]) -> list[str]:
    return subprocess.run(
        ["git", *git_arguments], capture_output=True, text=True, check=True
    ).stdout.split()


@dataclass(frozen=True)
class OutgoingPush:
    remote_name: str
    remote_url: str
    pushed_shas: list[str]

    @classmethod
    def from_hook_input(cls, arguments: list[str], ref_lines: Iterable[str]) -> "OutgoingPush":
        _, remote_name, remote_url = arguments
        local_shas = (line.split()[1] for line in ref_lines)
        pushed_shas = [sha for sha in local_shas if not _is_ref_deletion(sha)]
        return cls(remote_name, remote_url, pushed_shas)

    def find_new_commits(self) -> list[str]:
        if not self.pushed_shas:
            return []
        return _list_revisions(
            ["rev-list", *self.pushed_shas, "--not", f"--remotes={self.remote_name}"]
        )

    def find_new_tips(self) -> set[str]:
        if not self.pushed_shas:
            return set()
        tips = _list_revisions(["rev-list", "--no-walk", *self.pushed_shas])
        new_tips = set(tips) & set(self.find_new_commits())
        if len(new_tips) <= 1:
            return new_tips
        return set(_list_revisions(["merge-base", "--independent", *new_tips]))
