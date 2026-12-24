import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from repository_audit.git import run_git
from skill_run_tracking.run_count_store import SESSION_ID_VARIABLE

UNREVIEWED_SESSION_ID = "repository-audit"
PUSHED_REF = "refs/heads/repository-audit"
NO_COMMIT = "0" * 40


@dataclass(frozen=True)
class GitPushHooks:
    turned_on: list[str]
    turned_off: list[str]
    blocks: bool | None = None
    output: str = ""


def check_git_push_hooks(repository_path: Path) -> GitPushHooks:
    listing = run_git(repository_path, "hook", "list", "pre-push", check=False).stdout
    entries = [line.rpartition("\t") for line in listing.splitlines()]
    turned_on = [name for state, _, name in entries if not state]
    turned_off = [name for state, _, name in entries if state]
    if not turned_on:
        return GitPushHooks(turned_on, turned_off)
    blocks, output = _run_as_a_first_push(repository_path)
    return GitPushHooks(turned_on, turned_off, blocks, output)


def _run_as_a_first_push(repository_path: Path) -> tuple[bool, str]:
    head_lookup = run_git(repository_path, "rev-parse", "--verify", "-q", "HEAD", check=False)
    head = head_lookup.stdout.strip() or NO_COMMIT
    remote_url = run_git(repository_path, "remote", "get-url", "origin", check=False).stdout.strip()
    # git reopens this path for every hook, so a pipe would be empty after the first one read it.
    with tempfile.NamedTemporaryFile("w") as ref_lines:
        ref_lines.write(f"{PUSHED_REF} {head} {PUSHED_REF} {NO_COMMIT}\n")
        ref_lines.flush()
        result = run_git(
            repository_path,
            *("hook", "run", f"--to-stdin={ref_lines.name}", "pre-push", "--"),
            *("origin", remote_url or "origin"),
            env=os.environ | {SESSION_ID_VARIABLE: UNREVIEWED_SESSION_ID},
            check=False,
        )
    return result.returncode != 0, (result.stdout + result.stderr).strip()
