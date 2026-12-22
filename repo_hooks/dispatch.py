"""Plugin hook entry point: run the hooks of the repository a session is changing.

A cloud project thread loads no repository's `.claude/settings.json` hooks, so this runs them.
"""

from __future__ import annotations

import json
import os
import signal
import sys
import time
from collections.abc import Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from hook_settings import parse
from report import RepoEvent, Report, is_edit
from repos import Repo, Session
from runner import run
from set_up import locked

# What malformed settings or JSON, and a failing git or filesystem, raise here.
EXPECTED_ERRORS = (OSError, ValueError)
HOOKS_FILE = Path(__file__).resolve().parents[1] / "hooks" / "hooks.json"
# Left of this script's own timeout, so what has been collected is still reported.
REPORT_SECONDS = 60


def budget_seconds(event: str) -> float:
    """How long the hooks of one `event` may take together."""
    groups = json.loads(HOOKS_FILE.read_text())["hooks"][event]
    timeouts = (hook["timeout"] for group in groups for hook in group["hooks"] if "timeout" in hook)
    return next(timeouts) - REPORT_SECONDS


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
    """The repositories an event may concern: the one holding an edited file, or all of them
    on a stop.
    """
    if not is_edit(str(payload["hook_event_name"])):
        return session.repos()
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    repo = session.repo_of(Path(str(file_path)).resolve()) if file_path else None
    return [repo] if repo else []


def subject(payload: dict[str, object]) -> str | None:
    """What a matcher is compared with, or None for an event that takes no matcher."""
    event = str(payload["hook_event_name"])
    if is_edit(event):
        return str(payload.get("tool_name", ""))
    if event == "SubagentStop":
        return str(payload.get("agent_type", ""))
    if event == "SessionStart":
        return str(payload["source"])
    return None


def set_up_repo(repo: Repo, settings: dict[str, object], event: RepoEvent) -> Report:
    """Run the repository's SessionStart hooks that haven't succeeded yet, ahead of `event`."""
    payload = event.payload | {"hook_event_name": "SessionStart", "source": "startup"}
    start = RepoEvent(event.directory, payload, event.deadline)
    report = Report()
    with locked(repo, str(payload["session_id"])) as record:
        for hook in parse(settings, start.name, subject(payload)):
            if record.done(hook):
                continue
            said = run(hook, start)
            record.add(hook, said)
            report.add(said)
        # Context on a stop keeps the agent going, so it waits for the next edit.
        report.context = record.take_context() if is_edit(event.name) else []
    return report


def run_repo(repo: Repo, event: RepoEvent) -> Report:
    """A stop concerns only a repository with changes."""
    ref = repo.default_ref()
    if ref is None:
        if not repo.declares_hooks():
            return Report()
        why = "no default branch found. Set it with `git remote set-head origin --auto`."
        return Report(messages=[event.skipped(why)])
    if not is_edit(event.name) and not repo.has_changes(ref):
        return Report()
    settings = repo.settings(ref)
    # Read before setup, so malformed settings can't discard what setup said.
    hooks = parse(settings, event.name, subject(event.payload))
    report = set_up_repo(repo, settings, event)
    for hook in hooks:
        report.add(run(hook, event))
    return report


def dispatch(payload: dict[str, object], session: Session) -> dict[str, object] | None:
    name = str(payload["hook_event_name"])
    deadline = time.monotonic() + budget_seconds(name)
    report = Report()
    for repo in targets(payload, session):
        event = RepoEvent(repo.path, payload, deadline)
        try:
            report.add(run_repo(repo, event))
        except EXPECTED_ERRORS as error:  # one repository's bad settings must not hide the others
            report.messages.append(event.skipped(str(error)))
    return report.output(name)


def main() -> None:
    # Exit through the exception handlers, which kill the running hook before the lock is freed.
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(128 + signum))
    try:
        session = session_from(os.environ)
        if session is None:
            return
        output = dispatch(json.load(sys.stdin), session)
    except EXPECTED_ERRORS as error:  # say so, or a broken dispatcher looks like passing hooks
        output = {"systemMessage": f"Repository hooks did not run: {error}"}
    if output:
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
