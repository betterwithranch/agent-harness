import subprocess
from collections.abc import Iterable
from dataclasses import dataclass


def _is_ref_deletion(local_sha: str) -> bool:
    return not local_sha.strip("0")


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

    def find_pushed_commits(self) -> set[str]:
        if not self.pushed_shas:
            return set()
        peeled_revisions = [f"{sha}^{{commit}}" for sha in self.pushed_shas]
        return set(
            subprocess.run(
                ["git", "rev-parse", *peeled_revisions],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.split()
        )

    def find_new_commits(self) -> list[str]:
        if not self.pushed_shas:
            return []
        return subprocess.run(
            ["git", "rev-list", *self.pushed_shas, "--not", f"--remotes={self.remote_name}"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()
