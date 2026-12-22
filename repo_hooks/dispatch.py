"""Plugin hook entry point: run the hooks of the repository a session is changing.

A cloud project thread loads no repository's `.claude/settings.json` hooks, so this runs them.
"""

from __future__ import annotations

import hashlib
import json
import os
import signal
import sys
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from hook_settings import CommandHook, Rejected, parse
from report import RepoEvent, Report
from repos import Repo, Session
from runner import run
from session_file import SessionFile

# What malformed settings or JSON, and a failing git or filesystem, raise here.
EXPECTED_ERRORS = (OSError, ValueError)
# Under the timeout in hooks.json, so what has been collected is still reported.
BUDGET_SECONDS = 1740


class RepoSetUp:
    """One repository's SessionStart state in this session: the hooks that have succeeded,
    and what they said that no edit has passed on yet.
    """

    def __init__(self, file: SessionFile) -> None:
        self._file = file
        state = file.load()
        self._done: list[str] = state.get("done", [])
        self._context: list[str] = state.get("context", [])

    def done(self, hook: CommandHook | Rejected) -> bool:
        return hook.key in self._done

    def add(self, hook: CommandHook | Rejected, said: Report) -> None:
        """Keep the hook's context, and mark it done unless it failed."""
        self._context += said.context
        if not said.failed:
            self._done.append(hook.key)
        self._save()

    def take_context(self) -> list[str]:
        context, self._context = self._context, []
        self._save()
        return context

    def _save(self) -> None:
        self._file.save({"done": self._done, "context": self._context})


class SetUp:
    def __init__(self, directory: Path, session_id: str) -> None:
        self._directory = directory
        self._session_id = session_id

    @contextmanager
    def locked(self, repo: Repo) -> Iterator[RepoSetUp]:
        """`repo`'s state. This session's other hooks for `repo` wait until the block ends."""
        import fcntl  # POSIX only: the script must still load, and do nothing, on Windows.

        digest = hashlib.sha256(str(repo.path).encode()).hexdigest()[:16]
        file = SessionFile(self._directory, f"{self._session_id}-{digest}")
        self._directory.mkdir(parents=True, exist_ok=True)
        with file.path.with_suffix(".lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield RepoSetUp(file)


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
    on a stop. `covers` says which of those it does.
    """
    if payload["hook_event_name"] == "PostToolUse":
        tool_input = payload.get("tool_input") or {}
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
        repo = session.repo_of(Path(file_path).resolve()) if file_path else None
        return [repo] if repo else []
    return session.repos()


def covers(payload: dict[str, object], repo: Repo) -> bool:
    """A stop concerns only a repository with changes."""
    return payload["hook_event_name"] == "PostToolUse" or repo.has_changes()


def subject(payload: dict[str, object]) -> str | None:
    if payload["hook_event_name"] == "PostToolUse":
        return str(payload.get("tool_name", ""))
    if payload["hook_event_name"] == "SubagentStop":
        return str(payload.get("agent_type", ""))
    return None


def set_up_repo(repo: Repo, settings: dict[str, object], event: RepoEvent, set_up: SetUp) -> Report:
    """Run the repository's SessionStart hooks that haven't succeeded yet, ahead of `event`."""
    payload = event.payload | {"hook_event_name": "SessionStart", "source": "startup"}
    start = RepoEvent(event.directory, payload, event.deadline)
    report = Report()
    with set_up.locked(repo) as record:
        for hook in parse(settings, start.name, "startup"):
            if record.done(hook):
                continue
            said = run(hook, start)
            record.add(hook, said)
            report.add(said)
        # Context on a stop keeps the agent going, so it waits for the next edit.
        report.context = record.take_context() if event.name == "PostToolUse" else []
    return report


def run_repo(repo: Repo, event: RepoEvent, set_up: SetUp) -> Report:
    ref = repo.default_ref()
    if ref is None:
        message = (
            f"{event.prefix} hooks did not run: no default branch found. "
            "Set it with `git remote set-head origin --auto`."
        )
        return Report(messages=[message])
    settings = repo.settings(ref)
    # Read before setup, so malformed settings can't discard what setup said.
    hooks = parse(settings, event.name, subject(event.payload))
    report = set_up_repo(repo, settings, event, set_up)
    for hook in hooks:
        report.add(run(hook, event))
    return report


def dispatch(
    payload: dict[str, object], session: Session, set_up: SetUp
) -> dict[str, object] | None:
    deadline = time.monotonic() + BUDGET_SECONDS
    report = Report()
    for repo in targets(payload, session):
        event = RepoEvent(repo.path, payload, deadline)
        try:
            if covers(payload, repo):
                report.add(run_repo(repo, event, set_up))
        except EXPECTED_ERRORS as error:  # one repository's bad settings must not hide the others
            report.messages.append(f"{event.prefix} hooks did not run: {error}")
    return report.output(str(payload["hook_event_name"]))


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
