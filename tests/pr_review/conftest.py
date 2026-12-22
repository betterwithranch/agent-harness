import json
import os
import sys

import pytest
from git_repo import commit, git

FAKE_GH = f"""#!{sys.executable}
import json, os, sys
responses = json.loads(os.environ["GH_RESPONSES"])
if sys.argv[2] not in responses:
    sys.exit(f"no response for {{sys.argv[2]}}")
print(json.dumps(responses[sys.argv[2]]))
"""


class FakeGitHub:
    """What the fake `gh` answers, by endpoint. Any other endpoint fails."""

    def __init__(self, monkeypatch):
        self.monkeypatch = monkeypatch
        self.responses = {}
        self.publish()

    def publish(self):
        self.monkeypatch.setenv("GH_RESPONSES", json.dumps(self.responses))

    def has_repository(self):
        self.responses["repos/{owner}/{repo}"] = {
            "full_name": "octo/app",
            "default_branch": "main",
        }
        self.publish()

    def has_pull(self, number, base):
        pull = {"number": number, "base": {"ref": base}, "title": "Add b", "body": "Why"}
        self.responses[f"repos/{{owner}}/{{repo}}/pulls/{number}"] = pull
        self.publish()
        return pull

    def has_open_pulls(self, *pulls, owner="octo"):
        endpoint = f"repos/{{owner}}/{{repo}}/pulls?head={owner}:feature&state=open"
        self.responses[endpoint] = list(pulls)
        self.publish()


@pytest.fixture(autouse=True)
def environment(tmp_path, monkeypatch):
    gh = tmp_path / "bin" / "gh"
    gh.parent.mkdir()
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{gh.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "dev")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "dev@example.com")


@pytest.fixture
def github(monkeypatch):
    return FakeGitHub(monkeypatch)


@pytest.fixture
def origin(tmp_path):
    """A bare repository: main, a release branch off it, and feature off release as PR 7."""
    seed = tmp_path / "seed"
    seed.mkdir()
    git(seed, "init", "-q", "-b", "main")
    commit(seed, "base")
    git(seed, "checkout", "-qb", "release")
    commit(seed, "released")
    git(seed, "checkout", "-qb", "feature")
    commit(seed, "first")
    commit(seed, "second")
    git(seed, "update-ref", "refs/pull/7/head", "feature")
    bare = tmp_path / "octo" / "app.git"
    git(tmp_path, "clone", "-q", "--mirror", str(seed), str(bare))
    git(bare, "symbolic-ref", "HEAD", "refs/heads/main")
    return bare


@pytest.fixture
def clone(tmp_path, origin):
    """A checkout of origin on the feature branch, which tests run inside."""
    directory = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(origin), str(directory))
    git(directory, "checkout", "-q", "feature")
    return directory


@pytest.fixture
def in_clone(clone, monkeypatch):
    monkeypatch.chdir(clone)
    return clone
