import json
import subprocess

import pytest
from repos import Session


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
def workspace(tmp_path):
    directory = tmp_path / "workspace"
    directory.mkdir()
    return directory


@pytest.fixture
def recorded():
    """The session's record: every repository `make_repo` makes is one it was given."""
    return {}


@pytest.fixture
def make_repo(workspace, recorded):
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
        recorded[str(path.resolve())] = f"https://github.com/acme/{name}"
        return path

    return make


@pytest.fixture
def session(workspace, recorded):
    return Session(root=workspace, recorded=recorded, root_loads_natively=True)
