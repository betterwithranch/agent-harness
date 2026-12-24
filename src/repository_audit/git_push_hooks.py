import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from repository_audit.git import run_git

UNREVIEWED_SESSION_ID = "repository-audit"
NO_COMMIT = "0" * 40


class GitPushHooksStatus(str, Enum):
    MISSING = "missing"
    TURNED_OFF = "turned_off"
    BLOCKS = "blocks"
    PASSES = "passes"


@dataclass(frozen=True)
class GitPushHooks:
    status: GitPushHooksStatus
    turned_on: list[str]
    turned_off: list[str]
    output: str = ""


def check_git_push_hooks(repository_path: Path) -> GitPushHooks:
    listing = run_git(repository_path, "hook", "list", "pre-push", check=False).stdout
    entries = [line.rpartition("\t") for line in listing.splitlines()]
    turned_on = [name for state, _, name in entries if not state]
    turned_off = [name for state, _, name in entries if state]
    if not turned_on:
        status = GitPushHooksStatus.TURNED_OFF if turned_off else GitPushHooksStatus.MISSING
        return GitPushHooks(status, turned_on, turned_off)
    exit_code, output = _run_as_a_first_push(repository_path)
    status = GitPushHooksStatus.BLOCKS if exit_code else GitPushHooksStatus.PASSES
    return GitPushHooks(status, turned_on, turned_off, output)


def _run_as_a_first_push(repository_path: Path) -> tuple[int, str]:
    head = run_git(repository_path, "rev-parse", "HEAD").stdout.strip()
    remote_url = run_git(repository_path, "remote", "get-url", "origin", check=False).stdout.strip()
    result = run_git(
        repository_path,
        *("hook", "run", "--to-stdin=/dev/stdin", "pre-push", "--"),
        *("origin", remote_url or "origin"),
        input=f"refs/heads/main {head} refs/heads/main {NO_COMMIT}\n",
        env=os.environ | {"CLAUDE_CODE_SESSION_ID": UNREVIEWED_SESSION_ID},
        check=False,
    )
    return result.returncode, (result.stdout + result.stderr).strip()
