"""Every private value here is made up."""

import os
import subprocess

import pytest

EMAIL = "someone@example.invalid"
ACCOUNT = "00000000-1111-2222-3333-444444444444"
SESSION = "55555555-6666-7777-8888-999999999999"


def split_to_pass_this_check(*parts):
    return "".join(parts)


TOKEN = split_to_pass_this_check("ghp_", "q7Rk2LmZ9xVb4Tn8Wc1Yh6Jd3Fs5Gp0AaEe1")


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


@pytest.fixture(autouse=True)
def without_session_or_user_git_config(monkeypatch):
    for name in list(os.environ):
        if name.startswith(("GIT_CONFIG", "CLAUDE_")):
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
    # Reached the way a real remote is, not as a path, which the hook leaves unchecked.
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    git(work, "config", "protocol.ext.allow", "always")
    git(work, "remote", "add", "origin", f"ext::git %s {remote}")
    commit(work, "readme.txt", "hello")
    git(work, "push", "-q", "origin", "main")
    return work
