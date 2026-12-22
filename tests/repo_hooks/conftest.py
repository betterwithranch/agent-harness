import json
import subprocess
import time

import pytest
from dispatch import session_from
from hook_settings import parse
from report import RepoEvent


def git(directory, *arguments):
    subprocess.run(
        ["git", "-C", str(directory), "-c", "user.name=t", "-c", "user.email=t@example.com"]
        + list(arguments),
        check=True,
        capture_output=True,
    )


def command(text, **fields):
    return {"type": "command", "command": text, **fields}


@pytest.fixture
def make_hook():
    def make(text, **fields):
        settings = {"hooks": {"Stop": [{"hooks": [command(text, **fields)]}]}}
        [hook] = parse(settings, "Stop", None)
        return hook

    return make


@pytest.fixture
def workspace(tmp_path):
    directory = tmp_path / "workspace"
    directory.mkdir()
    return directory


@pytest.fixture
def make_repo(workspace):
    """A clone-like repository whose default branch holds the given hooks."""

    def make(name, hooks=None):
        path = workspace / name
        (path / ".claude").mkdir(parents=True)
        git(path, "init", "-q")
        (path / ".claude" / "settings.json").write_text(json.dumps({"hooks": hooks or {}}))
        git(path, "add", "-A")
        git(path, "commit", "-qm", "init")
        git(path, "remote", "add", "origin", f"https://github.com/acme/{name}")
        git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
        return path

    return make


@pytest.fixture
def make_session():
    def make(root, *, project_thread=False):
        environment = {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(root)}
        if project_thread:
            environment["CLAUDE_CODE_PROJECTS_SESSION"] = "1"
        return session_from(environment)

    return make


@pytest.fixture
def session(make_session, workspace):
    return make_session(workspace)


@pytest.fixture
def make_event(tmp_path):
    def make(name="Stop", seconds_left=60, **payload):
        deadline = time.monotonic() + seconds_left
        return RepoEvent(tmp_path, {"hook_event_name": name, **payload}, deadline)

    return make
