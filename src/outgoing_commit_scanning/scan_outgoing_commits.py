import os
import subprocess
import sys

READ_LINKED_WORKTREE_OBJECTS_OPTION = "--allow-external-objects"


def _find_commits_missing_from_remote(remote_name: str, pushed_shas: list[str]) -> str:
    return subprocess.run(
        ["git", "rev-list", *pushed_shas, "--not", f"--remotes={remote_name}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _compose_environment_with_rules(rules: str) -> dict[str, str]:
    return {**os.environ, "BETTERLEAKS_CONFIG_TOML": rules}


def scan_outgoing_commits(
    remote_name: str, pushed_shas: list[str], rules: str | None = None
) -> int:
    if not pushed_shas:
        return 0
    outgoing_shas = _find_commits_missing_from_remote(remote_name, pushed_shas)
    try:
        return subprocess.run(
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
            env=_compose_environment_with_rules(rules) if rules else None,
            text=True,
            check=False,
        ).returncode
    except FileNotFoundError:
        print("Install betterleaks to push: pip install betterleaks-cli", file=sys.stderr)
        return 1
