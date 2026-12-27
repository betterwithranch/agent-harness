import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from repository_facts.git import run_git
from review_policy.required_skills import REQUIRED_SKILLS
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
    asks_for_reviews: bool = False


def probe_git_push_hooks(repository_path: Path) -> GitPushHooks:
    listing = run_git(repository_path, "hook", "list", "pre-push", check=False).stdout
    listed_hooks = [line.rpartition("\t") for line in listing.splitlines()]
    turned_on = [name for state, _, name in listed_hooks if not state]
    turned_off = [name for state, _, name in listed_hooks if state]
    if not turned_on:
        return GitPushHooks(turned_on, turned_off)
    blocks, output = _run_hooks_for_first_push(repository_path)
    asks_for_reviews = blocks and all(skill in output for skill in REQUIRED_SKILLS)
    return GitPushHooks(turned_on, turned_off, blocks, output, asks_for_reviews)


def _run_hooks_for_first_push(repository_path: Path) -> tuple[bool, str]:
    remote_url = run_git(repository_path, "remote", "get-url", "origin", check=False).stdout.strip()
    with tempfile.NamedTemporaryFile("w") as rereadable_ref_lines:
        rereadable_ref_lines.write(_format_first_push_ref_line(repository_path))
        rereadable_ref_lines.flush()
        hook_run = run_git(
            repository_path,
            *("hook", "run", f"--to-stdin={rereadable_ref_lines.name}", "pre-push", "--"),
            *("origin", remote_url or "origin"),
            env=os.environ | {SESSION_ID_VARIABLE: UNREVIEWED_SESSION_ID},
            check=False,
        )
    return hook_run.returncode != 0, (hook_run.stdout + hook_run.stderr).strip()


def _format_first_push_ref_line(repository_path: Path) -> str:
    head = run_git(repository_path, "rev-parse", "--verify", "-q", "HEAD", check=False)
    head_sha = head.stdout.strip() or NO_COMMIT
    return f"{PUSHED_REF} {head_sha} {PUSHED_REF} {NO_COMMIT}\n"
