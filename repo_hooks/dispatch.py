"""Plugin hook entry point: run the hooks of the repository a session is changing.

A cloud project thread loads no repository's `.claude/settings.json` hooks, so this runs them.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path

from handlers import Report, handlers, run
from repos import Repo, Session

# What malformed settings, a malformed payload or a failing filesystem raise here.
EXPECTED_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, re.error)


class SetUp:
    """Which repositories have had their SessionStart hooks run in this session."""

    def __init__(self, directory: Path, session_id: str) -> None:
        self._path = directory / f"{session_id}.json"
        self._done: list[str] = json.loads(self._path.read_text()) if self._path.exists() else []

    def claim(self, repo: Repo) -> bool:
        """True once per repository."""
        if str(repo.path) in self._done:
            return False
        self._done.append(str(repo.path))
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._done))
        return True


def session_from(environment: Mapping[str, str]) -> Session | None:
    """None where this plugin runs nothing: outside the cloud, or with no trusted owner."""
    owners = frozenset(
        owner.strip().lower()
        for owner in environment.get("HARNESS_TRUSTED_OWNERS", "").split(",")
        if owner.strip()
    )
    root = environment.get("CLAUDE_PROJECT_DIR")
    if environment.get("CLAUDE_CODE_REMOTE") != "true" or not owners or not root:
        return None
    return Session(
        root=Path(root).resolve(),
        trusted_owners=owners,
        # A project thread loads no repository hooks, even from the directory it starts in.
        # The variable is not documented.
        root_loads_natively=not environment.get("CLAUDE_CODE_PROJECTS_SESSION"),
    )


def targets(payload: dict[str, object], session: Session) -> list[Repo]:
    if payload["hook_event_name"] == "PostToolUse":
        tool_input = payload.get("tool_input") or {}
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
        repo = session.repo_of(Path(file_path).resolve()) if file_path else None
        return [repo] if repo else []
    return [repo for repo in session.repos() if repo.has_changes()]


def subject(payload: dict[str, object]) -> str | None:
    if payload["hook_event_name"] == "PostToolUse":
        return str(payload.get("tool_name", ""))
    if payload["hook_event_name"] == "SubagentStop":
        return str(payload.get("agent_type", ""))
    return None


def dispatch(
    payload: dict[str, object], session: Session, set_up: SetUp
) -> dict[str, object] | None:
    event = str(payload["hook_event_name"])
    report = Report()
    for repo in targets(payload, session):
        try:
            settings = repo.settings()
            if set_up.claim(repo):
                start = payload | {"hook_event_name": "SessionStart", "source": "startup"}
                for handler in handlers(settings, "SessionStart", "startup"):
                    run(handler, start, repo.path, report)
            for handler in handlers(settings, event, subject(payload)):
                run(handler, payload, repo.path, report)
        except EXPECTED_ERRORS as error:  # one repository's bad settings must not hide the others
            report.messages.append(f"[{repo.name}] {event} hooks did not run: {error}")
    return report.output(event)


def main() -> None:
    try:
        session = session_from(os.environ)
        if session is None:
            return
        payload = json.load(sys.stdin)
        directory = Path(os.environ["CLAUDE_PLUGIN_DATA"]) / "repo-hooks"
        output = dispatch(payload, session, SetUp(directory, str(payload["session_id"])))
    except EXPECTED_ERRORS as error:  # say so, or a broken dispatcher looks like passing hooks
        output = {"systemMessage": f"Repository hooks did not run: {error}"}
    if output:
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
