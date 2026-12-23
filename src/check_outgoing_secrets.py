import subprocess
import sys
from collections.abc import Iterable

READ_LINKED_WORKTREE_OBJECTS_OPTION = "--allow-external-objects"


def _is_ref_deletion(local_sha: str) -> bool:
    return not local_sha.strip("0")


def _read_pushed_shas(ref_lines: Iterable[str]) -> list[str]:
    local_shas = (line.split()[1] for line in ref_lines)
    return [sha for sha in local_shas if not _is_ref_deletion(sha)]


def main() -> None:
    remote_name = sys.argv[1]
    pushed_shas = _read_pushed_shas(sys.stdin)
    if not pushed_shas:
        return
    outgoing_shas = subprocess.run(
        ["git", "rev-list", *pushed_shas, "--not", f"--remotes={remote_name}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    try:
        scan = subprocess.run(
            [
                "betterleaks",
                "git",
                ".",
                "--commit-list-file=-",
                "--include=merges,commit-messages",
                READ_LINKED_WORKTREE_OBJECTS_OPTION,
                "--redact",
            ],
            input=outgoing_shas,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        sys.exit("Install betterleaks to push: pip install betterleaks-cli")
    sys.exit(scan.returncode)


if __name__ == "__main__":
    main()
