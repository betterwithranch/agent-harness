import os
import subprocess
import sys

from commit_scanner.search_rules import format_search_rules

READ_LINKED_WORKTREE_OBJECTS_OPTION = "--allow-external-objects"


class CommitScanner:
    def __init__(self, rules: str | None) -> None:
        self._rules = rules

    @classmethod
    def for_secrets(cls) -> "CommitScanner":
        return cls(rules=None)

    @classmethod
    def for_values(cls, values: dict[str, str]) -> "CommitScanner":
        return cls(rules=format_search_rules(values))

    def scan(self, commits: list[str]) -> int:
        uses_default_rules = self._rules is None
        has_nothing_to_search_for = self._rules == ""
        if has_nothing_to_search_for or not commits:
            return 0
        environment = (
            None if uses_default_rules else {**os.environ, "BETTERLEAKS_CONFIG_TOML": self._rules}
        )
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
