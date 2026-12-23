"""Stop hook: run the `Stop` hooks of each repository the session changed.

A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

from declared_hook import DeclaredHook
from hook_outcome import HookOutcome
from repository import Repository

# What a failing git or filesystem, and malformed settings, raise here.
SETUP_ERRORS = (
    OSError,
    ValueError,
    LookupError,
    TypeError,
    AttributeError,
    subprocess.CalledProcessError,
    re.error,
)


def session_repositories(environ: Mapping[str, str]) -> list[Repository]:
    """The repositories whose hooks Claude Code doesn't run itself."""
    if environ.get("CLAUDE_CODE_REMOTE") != "true":
        return []
    root = Path(environ["CLAUDE_PROJECT_DIR"])
    if (root / ".git").exists():
        # Outside a project thread, Claude Code loads the hooks of the repository it starts in.
        # The variable is not documented.
        return [Repository(root)] if environ.get("CLAUDE_CODE_PROJECTS_SESSION") else []
    return [Repository(path) for path in sorted(root.iterdir()) if (path / ".git").exists()]


def stop_outcomes(repository: Repository, payload: dict[str, object]) -> list[HookOutcome]:
    ref = repository.default_ref()
    if ref is None:
        if not repository.has_settings_file():
            return []
        why = "no default branch. Set it with `git remote set-head origin --auto`."
        return [HookOutcome.failure(f"[{repository.path}] hooks did not run: {why}")]
    if not repository.has_changes(ref):
        return []
    settings = repository.settings(ref)
    stop_hooks = DeclaredHook.from_settings(settings, "Stop")
    if not stop_hooks:
        return []
    set_up = _set_up(repository, settings, payload)
    return set_up + [
        hook.run(f"[{repository.path}] Stop hook", repository.path, payload) for hook in stop_hooks
    ]


def _set_up(
    repository: Repository, settings: dict, payload: dict[str, object]
) -> list[HookOutcome]:
    """Run the `SessionStart` hooks, until they have all succeeded once in this session."""
    done = repository.git_dir() / f"agent-harness-set-up-{payload['session_id']}"
    if done.exists():
        return []
    start = payload | {"hook_event_name": "SessionStart", "source": "startup"}
    label = f"[{repository.path}] SessionStart hook"
    outcomes = [
        hook.run(label, repository.path, start)
        for hook in DeclaredHook.from_settings(settings, "SessionStart", "startup")
    ]
    if all(outcome.succeeded for outcome in outcomes):
        done.touch()
    # A SessionStart hook can't block, so what would block is only told to the user.
    return [
        HookOutcome.failure(outcome.block_reason) if outcome.block_reason else outcome
        for outcome in outcomes
    ]


def stop_response(outcomes: list[HookOutcome]) -> dict[str, str]:
    response: dict[str, str] = {}
    if reasons := [outcome.block_reason for outcome in outcomes if outcome.block_reason]:
        response |= {"decision": "block", "reason": "\n\n".join(reasons)}
    if messages := [outcome.message for outcome in outcomes if outcome.message]:
        response["systemMessage"] = "\n".join(messages)
    return response


def main() -> None:
    payload = json.load(sys.stdin)
    outcomes: list[HookOutcome] = []
    for repository in session_repositories(os.environ):
        try:
            outcomes += stop_outcomes(repository, payload)
        except SETUP_ERRORS as error:  # one repository's broken setup must not hide the others
            message = f"[{repository.path}] hooks did not run: {error}"
            outcomes.append(HookOutcome.failure(message))
    if response := stop_response(outcomes):
        sys.stdout.write(json.dumps(response))


if __name__ == "__main__":
    main()
