import os
import subprocess
import sys

READ_LINKED_WORKTREE_OBJECTS_OPTION = "--allow-external-objects"


def _compose_rule(rule_id: str, rule_field: str, value: str) -> str:
    return f"[[rules]]\nid = \"{rule_id}\"\n{rule_field} = '''(?i)\\Q{value}\\E'''\n"


def _compose_rules(values: dict[str, str]) -> str:
    return "".join(
        _compose_rule(value_name, "regex", value)
        + _compose_rule(f"{value_name}-in-file-name", "path", value)
        for value_name, value in values.items()
    )


def _scan(commits: list[str], environment: dict[str, str] | None = None) -> int:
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
    if not commits:
        return 0
    return _scan(commits)


def find_values(commits: list[str], values: dict[str, str]) -> int:
    if not commits or not values:
        return 0
    return _scan(commits, {**os.environ, "BETTERLEAKS_CONFIG_TOML": _compose_rules(values)})
