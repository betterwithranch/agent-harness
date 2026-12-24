import os
import subprocess

from commit_scanner.search_rules import format_search_rules

READ_LINKED_WORKTREE_OBJECTS_OPTION = "--allow-external-objects"


class CommitScanner:
    def __init__(self, forbidden_values: dict[str, str]) -> None:
        self._forbidden_values = forbidden_values

    def scan(self, commits: list[str]) -> int:
        if not commits:
            return 0
        rules = format_search_rules(self._forbidden_values)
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
            env={**os.environ, "BETTERLEAKS_CONFIG_TOML": rules},
            text=True,
            check=False,
        ).returncode
