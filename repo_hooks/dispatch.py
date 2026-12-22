"""Plugin hook entry point: run the hooks of the repository a session is changing.

A cloud project thread loads no repository's `.claude/settings.json` hooks, so this runs them.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import signal
import sys
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from handlers import Report, handlers, run
from repos import Repo, Session
from session_file import SessionFile

# What malformed settings, a malformed payload or a failing filesystem raise here.
EXPECTED_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, re.error)
# Under the timeout in hooks.json, so what has been collected is still reported.
BUDGET_SECONDS = 1740


class SetUp:
    """Which repositories have had their SessionStart hooks succeed in this session."""

    def __init__(self, directory: Path, session_id: str) -> None:
        self._file = SessionFile(directory, session_id)

    @contextmanager
    def succeeded(self, repo: Repo) -> Iterator[list[str]]:
        """The keys of `repo`'s handlers that have succeeded. Keys added in the block are saved.

        Other hooks of this session wait until the block ends.
        """
        self._file.path.parent.mkdir(parents=True, exist_ok=True)
        with self._file.path.with_suffix(".lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            records = self._file.load()
            try:
                yield records.setdefault(str(repo.path), [])
            finally:
                self._file.save(records)


def session_from(environment: Mapping[str, str]) -> Session | None:
    """None outside a cloud session, where Claude Code loads repository hooks itself."""
    root = environment.get("CLAUDE_PROJECT_DIR")
    if environment.get("CLAUDE_CODE_REMOTE") != "true" or not root:
        return None
    return Session(
        root=Path(root).resolve(),
        # A project thread loads no repository hooks, even from the directory it starts in.
        # The variable is not documented.
        root_loads_natively=not environment.get("CLAUDE_CODE_PROJECTS_SESSION"),
    )


def targets(payload: dict[str, object], session: Session) -> list[Repo]:
    """The repositories the event concerns. A stop runs hooks only in those with changes."""
    if payload["hook_event_name"] == "PostToolUse":
        tool_input = payload.get("tool_input") or {}
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
        repo = session.repo_of(Path(file_path).resolve()) if file_path else None
        return [repo] if repo else []
    return session.repos()


def subject(payload: dict[str, object]) -> str | None:
    if payload["hook_event_name"] == "PostToolUse":
        return str(payload.get("tool_name", ""))
    if payload["hook_event_name"] == "SubagentStop":
        return str(payload.get("agent_type", ""))
    return None


def set_up_repo(
    repo: Repo,
    settings: dict[str, object],
    payload: dict[str, object],
    set_up: SetUp,
    report: Report,
    deadline: float,
) -> None:
    """Run the repository's SessionStart hooks that haven't succeeded yet."""
    start = payload | {"hook_event_name": "SessionStart", "source": "startup"}
    with set_up.succeeded(repo) as done:
        for handler in handlers(settings, "SessionStart", "startup", repo.name, report):
            key = json.dumps(handler, sort_keys=True)
            if key not in done and run(handler, start, repo.path, report, deadline):
                done.append(key)


def dispatch(
    payload: dict[str, object], session: Session, set_up: SetUp
) -> dict[str, object] | None:
    event = str(payload["hook_event_name"])
    deadline = time.monotonic() + BUDGET_SECONDS
    report = Report()
    for repo in targets(payload, session):
        try:
            if event != "PostToolUse" and not repo.has_changes():
                continue
            ref = repo.default_ref()
            if ref is None:
                report.messages.append(
                    f"[{repo.name}] {event} hooks did not run: no default branch found. "
                    "Set it with `git remote set-head origin --auto`."
                )
                continue
            settings = repo.settings(ref)
            setup_report = Report()
            set_up_repo(repo, settings, payload, set_up, setup_report, deadline)
            report.messages += setup_report.messages
            # Context on a stop keeps the agent going, so setup output is dropped there.
            if event == "PostToolUse":
                report.context += setup_report.context
            for handler in handlers(settings, event, subject(payload), repo.name, report):
                run(handler, payload, repo.path, report, deadline)
        except EXPECTED_ERRORS as error:  # one repository's bad settings must not hide the others
            report.messages.append(f"[{repo.name}] {event} hooks did not run: {error}")
    return report.output(event)


def main() -> None:
    # Exit through the exception handlers, which kill the running hook before the lock is freed.
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(128 + signum))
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
