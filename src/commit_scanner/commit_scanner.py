import os
import subprocess
import sys

from commit_scanner.search_rules import format_search_rules

READ_LINKED_WORKTREE_OBJECTS_OPTION = "--allow-external-objects"


class CommitScanner:
    def __init__(self, environment_settings: dict[str, str]) -> None:
        self._environment_settings = environment_settings

    @classmethod
    def for_secrets(cls) -> "CommitScanner":
        return cls(environment_settings={})

    @classmethod
    def for_personal_details(cls, personal_details: dict[str, str]) -> "CommitScanner":
        return cls(
            environment_settings={"BETTERLEAKS_CONFIG_TOML": format_search_rules(personal_details)}
        )

    def scan(self, commits: list[str]) -> int:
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
                env={**os.environ, **self._environment_settings},
                text=True,
                check=False,
            ).returncode
        except FileNotFoundError:
            print("Install betterleaks to push: pip install betterleaks-cli", file=sys.stderr)
            return 1
