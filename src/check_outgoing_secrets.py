import subprocess
import sys


def main() -> None:
    remote_name = sys.argv[1]
    local_shas = [line.split()[1] for line in sys.stdin]
    # git sends an all-zero sha for a deleted ref.
    pushed_shas = [sha for sha in local_shas if sha.strip("0")]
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
                # A linked worktree's objects are outside its directory.
                "--allow-external-objects",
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
