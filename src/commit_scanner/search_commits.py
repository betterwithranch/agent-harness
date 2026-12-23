import os
import subprocess
import sys

from commit_scanner.search_rules import format_search_rules

READ_LINKED_WORKTREE_OBJECTS_OPTION = "--allow-external-objects"


def _scan(commits: list[str], environment: dict[str, str] | None = None) -> int:
    if not commits:
        return 0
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
            input="".join(f"{commit}\n" for commit in commits),
            env=environment,
            text=True,
            check=False,
        ).returncode
    except FileNotFoundError:
        print("Install betterleaks to push: pip install betterleaks-cli", file=sys.stderr)
        return 1


def find_secrets(commits: list[str]) -> int:
    return _scan(commits)


def find_values(commits: list[str], values: dict[str, str]) -> int:
    if not values:
        return 0
    return _scan(commits, {**os.environ, "BETTERLEAKS_CONFIG_TOML": format_search_rules(values)})
