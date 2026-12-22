import os
import shlex
from pathlib import Path

import pytest
from fake_github import FakeGitHub
from git_directory import GitDirectory


@pytest.fixture(autouse=True)
def git_identity(monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "dev")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "dev@example.com")
    monkeypatch.delenv("GIT_CONFIG_COUNT", raising=False)


@pytest.fixture
def github(tmp_path, monkeypatch):
    return FakeGitHub(tmp_path / "bin", monkeypatch)


@pytest.fixture
def origin(tmp_path):
    seed = GitDirectory(tmp_path / "seed")
    seed.path.mkdir()
    seed.git("init", "-q", "-b", "main")
    seed.commit("base")
    seed.git("checkout", "-qb", "release")
    seed.commit("released")
    seed.git("checkout", "-qb", "feature")
    seed.commit("first")
    seed.commit("second")
    seed.git("update-ref", "refs/pull/7/head", "feature")
    bare = GitDirectory(tmp_path / "octo" / "app.git")
    seed.git("clone", "-q", "--mirror", str(seed.path), str(bare.path))
    bare.git("symbolic-ref", "HEAD", "refs/heads/main")
    return bare.path


@pytest.fixture
def origin_url(tmp_path: Path, origin, monkeypatch):
    ssh = tmp_path / "ssh"
    ssh.write_text(f'for command; do :; done; cd "{tmp_path}" && eval "$command"')
    monkeypatch.setenv("GIT_SSH_COMMAND", f"sh {shlex.quote(str(ssh))}")
    monkeypatch.setenv("GIT_SSH_VARIANT", "simple")
    return f"git@github.com:{origin.relative_to(tmp_path).as_posix()}"


@pytest.fixture
def clone(tmp_path: Path, origin_url):
    directory = GitDirectory(tmp_path / "clone")
    GitDirectory(tmp_path).git("clone", "-q", origin_url, str(directory.path))
    directory.git("checkout", "-q", "feature")
    return directory


@pytest.fixture
def in_clone(clone, monkeypatch):
    monkeypatch.chdir(clone.path)
    return clone
