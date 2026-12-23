import re

# An older git ignores a config-defined hook without a word.
MINIMUM_GIT_VERSION = (2, 54)


def is_git_version_below_minimum(version_output: str) -> bool:
    major, minor = re.findall(r"\d+", version_output)[:2]
    return (int(major), int(minor)) < MINIMUM_GIT_VERSION


def compose_git_upgrade_notice(version_output: str) -> str:
    minimum_version_text = ".".join(map(str, MINIMUM_GIT_VERSION))
    return (
        f"Upgrade required: agent-harness needs git {minimum_version_text} or later. "
        f"Found {version_output.strip()}. Upgrade git, then start a new session."
    )
