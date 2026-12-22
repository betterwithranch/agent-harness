"""Plugin hook entry point: run the hooks of the repository a session is changing.

A cloud project thread loads no repository's `.claude/settings.json` hooks, so this runs them.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import sys
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

from handlers import Report, handlers, run
from repos import Repo, Session, SessionRepos, checkouts

# What malformed settings, a malformed payload or a failing filesystem raise here.
EXPECTED_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, re.error)
# The tool a cloud session calls after attaching a repository and cloning it. It fails for a
# repository that isn't attached. DirectoryAdded doesn't fire for a clone inside the start
# directory, which is where these land.
ATTACH_TOOL = "mcp__claude-code-remote__register_repo_root"
# Under the timeout in hooks.json, so what has been collected is still reported.
BUDGET_SECONDS = 1740


class SetUp:
    """Which repositories have had their SessionStart hooks succeed in this session."""

    def __init__(self, directory: Path, session_id: str) -> None:
        self._path = directory / f"{session_id}.json"

    @contextmanager
    def pending(self, repo: Repo) -> Iterator[Callable[[], None] | None]:
        """A call that records `repo` as set up, or None when it already is.

        Other hooks of this session wait until the block ends.
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.with_suffix(".lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            done = json.loads(self._path.read_text()) if self._path.exists() else []
            if str(repo.path) in done:
                yield None
            else:
                yield lambda: self._path.write_text(json.dumps([*done, str(repo.path)]))


def session_root(environment: Mapping[str, str]) -> Path | None:
    """The directory the session started in, or None outside a cloud session."""
    root = environment.get("CLAUDE_PROJECT_DIR")
    if environment.get("CLAUDE_CODE_REMOTE") != "true" or not root:
        return None
    return Path(root).resolve()


def handle(
    payload: dict[str, object],
    root: Path,
    environment: Mapping[str, str],
    data_directory: Path,
) -> dict[str, object] | None:
    event = payload["hook_event_name"]
    session_id = str(payload["session_id"])
    # `/clear` and forks change the session ID. The cloud session's ID stays.
    cloud_session = environment.get("CLAUDE_CODE_REMOTE_SESSION_ID") or session_id
    session_repos = SessionRepos(data_directory, cloud_session)
    if event == "SessionStart":
        session_repos.record_start(checkouts(root))
        return None
    if event == "PostToolUse" and payload.get("tool_name") == ATTACH_TOOL:
        attached = payload["tool_input"]
        directory = Path(attached.get("directory") or root / attached["repo"])
        session_repos.attach(directory, f"{attached['owner']}/{attached['repo']}")
        return None
    recorded = session_repos.recorded()
    if recorded is None:
        return {
            "systemMessage": "Repository hooks did not run: the repositories this session "
            "started with weren't recorded."
        }
    session = Session(
        root=root,
        recorded=recorded,
        # A project thread loads no repository hooks, even from the directory it starts in.
        # The variable is not documented.
        root_loads_natively=not environment.get("CLAUDE_CODE_PROJECTS_SESSION"),
    )
    return dispatch(payload, session, SetUp(data_directory, session_id))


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


def set_up_repo(
    repo: Repo,
    settings: dict[str, object],
    payload: dict[str, object],
    set_up: SetUp,
    report: Report,
    deadline: float,
) -> None:
    """Run the repository's SessionStart hooks, again next time unless they all succeed."""
    with set_up.pending(repo) as record:
        if record is None:
            return
        start = payload | {"hook_event_name": "SessionStart", "source": "startup"}
        succeeded = [
            run(handler, start, repo.path, report, deadline)
            for handler in handlers(settings, "SessionStart", "startup")
        ]
        if all(succeeded):
            record()


def dispatch(
    payload: dict[str, object], session: Session, set_up: SetUp
) -> dict[str, object] | None:
    event = str(payload["hook_event_name"])
    deadline = time.monotonic() + BUDGET_SECONDS
    report = Report()
    for repo in targets(payload, session):
        try:
            if repo.default_ref() is None:
                report.messages.append(
                    f"[{repo.name}] {event} hooks did not run: no default branch found. "
                    "Set it with `git remote set-head origin --auto`."
                )
                continue
            settings = repo.settings()
            setup_report = Report()
            set_up_repo(repo, settings, payload, set_up, setup_report, deadline)
            report.messages += setup_report.messages
            report.reasons += setup_report.reasons
            # Context on a stop keeps the agent going, so setup output is dropped there.
            if event == "PostToolUse":
                report.context += setup_report.context
            for handler in handlers(settings, event, subject(payload)):
                run(handler, payload, repo.path, report, deadline)
        except EXPECTED_ERRORS as error:  # one repository's bad settings must not hide the others
            report.messages.append(f"[{repo.name}] {event} hooks did not run: {error}")
    return report.output(event)


def main() -> None:
    try:
        root = session_root(os.environ)
        if root is None:
            return
        data_directory = Path(os.environ["CLAUDE_PLUGIN_DATA"]) / "repo-hooks"
        output = handle(json.load(sys.stdin), root, os.environ, data_directory)
    except EXPECTED_ERRORS as error:  # say so, or a broken dispatcher looks like passing hooks
        output = {"systemMessage": f"Repository hooks did not run: {error}"}
    if output:
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
