import os
import subprocess

import pytest

EMAIL = "someone@example.invalid"
SESSION = "a-session"


def git(directory, *arguments):
    command = ["git", "-C", str(directory), *arguments]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def commit(repo, name, content, message="change"):
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(content)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)


def bare_repository(path):
    subprocess.run(["git", "init", "-q", "--bare", str(path)], check=True)
    return path


def url_the_hook_checks(repository):
    return f"ext::git %s {repository}"


@pytest.fixture(autouse=True)
def without_session_or_user_git_config(monkeypatch):
    for name in list(os.environ):
        if name.startswith(("GIT_CONFIG", "CLAUDE_", "AGENT_HARNESS_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Someone")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", EMAIL)


@pytest.fixture
def remote(tmp_path):
    return bare_repository(tmp_path / "remote.git")


@pytest.fixture
def repo(tmp_path, remote):
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    git(work, "config", "protocol.ext.allow", "always")
    git(work, "remote", "add", "origin", url_the_hook_checks(remote))
    commit(work, "readme.txt", "hello")
    git(work, "push", "-q", "origin", "main")
    return work
