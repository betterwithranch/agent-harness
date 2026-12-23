import os
import subprocess

import pytest
from hook_process import HookProcess

import register_push_hook
from review_policy import REQUIRED_SKILLS
from skill_run_tracking import RunCountTracker


@pytest.fixture(autouse=True)
def isolated_environ(monkeypatch):
    for name in list(os.environ):
        if name.startswith(("GIT_", "CLAUDE_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Someone")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "someone@example.invalid")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "Someone")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "someone@example.invalid")


@pytest.fixture
def repository_with_remote(tmp_path):
    remote_path = tmp_path / "remote.git"
    repository_path = tmp_path / "work"
    for git_arguments in (
        ("init", "-q", "--bare", str(remote_path)),
        ("init", "-q", "-b", "main", str(repository_path)),
        ("-C", str(repository_path), "remote", "add", "origin", str(remote_path)),
        ("-C", str(repository_path), "commit", "-q", "--allow-empty", "-m", "first"),
    ):
        subprocess.run(["git", *git_arguments], check=True)
    return repository_path


@pytest.fixture
def env_file_path(tmp_path):
    return tmp_path / "env.sh"


@pytest.fixture
def registered_push_hook(monkeypatch, plugin_environ, env_file_path):
    for name, value in plugin_environ.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("CLAUDE_ENV_FILE", str(env_file_path))
    HookProcess(register_push_hook, os.environ.copy()).run({}).check_returncode()


@pytest.fixture
def run_in_session_shell(monkeypatch, env_file_path, repository_with_remote):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "a-session")
    monkeypatch.chdir(repository_with_remote)

    def run(command):
        return subprocess.run(
            ["bash", "-c", f". '{env_file_path}'\n{command}"],
            capture_output=True,
            text=True,
            check=False,
        )

    return run


@pytest.mark.usefixtures("registered_push_hook")
def test_blocks_a_push_until_every_required_skill_ran(run_in_session_shell, plugin_environ):
    blocked_push = run_in_session_shell("git push origin main")

    assert blocked_push.returncode == 1
    assert "Before pushing, run" in blocked_push.stderr

    run_count_tracker = RunCountTracker.for_session(plugin_environ, "a-session")
    for skill_name in REQUIRED_SKILLS:
        run_count_tracker.add_run(skill_name)

    assert run_in_session_shell("git push origin main").returncode == 0
