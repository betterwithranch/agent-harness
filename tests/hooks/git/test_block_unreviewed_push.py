import subprocess

import pytest

from hooks.git import block_unreviewed_push
from hooks.git.block_unreviewed_push import is_local_repository
from review_gate.missing_skills import missing_skills_message
from review_gate.plugin_options import load_plugin_options
from review_gate.run_counts import RunCounts
from review_gate.session_options import SessionOptions

SESSION_ID = "a-session"
REMOTE_URL = "https://host.invalid/owner/remote.git"


@pytest.fixture
def hook_command(module_command):
    def command(url):
        return [*module_command(block_unreviewed_push), "origin", url]

    return command


@pytest.fixture
def session_environ(plugin_environ):
    SessionOptions(plugin_environ, SESSION_ID).save(load_plugin_options({}))
    return plugin_environ | {"CLAUDE_CODE_SESSION_ID": SESSION_ID}


def test_blocks_an_unreviewed_push(hook_command, session_environ):
    result = subprocess.run(
        hook_command(REMOTE_URL), env=session_environ, capture_output=True, text=True, check=False
    )

    message = missing_skills_message(("code-review", "pr-review"), max_runs=3)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == f"Push blocked: {message}\n"


def test_allows_a_push_after_every_required_skill_ran(hook_command, session_environ):
    run_counts = RunCounts.for_session(session_environ, SESSION_ID)
    run_counts.increment("code-review")
    run_counts.increment("pr-review")

    result = subprocess.run(
        hook_command(REMOTE_URL), env=session_environ, capture_output=True, text=True, check=False
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_allows_an_unreviewed_push_to_a_local_repository(hook_command, tmp_path, plugin_environ):
    result = subprocess.run(
        hook_command(f"file://{tmp_path}/remote.git"),
        env=plugin_environ,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_blocks_a_push_without_a_session_id(hook_command, plugin_environ):
    result = subprocess.run(
        hook_command(REMOTE_URL), env=plugin_environ, capture_output=True, text=True, check=False
    )

    assert result.returncode == 1
    assert result.stderr.startswith("Push blocked: CLAUDE_CODE_SESSION_ID isn't set")


def test_blocks_a_push_from_a_session_without_saved_options(hook_command, plugin_environ):
    environ = plugin_environ | {"CLAUDE_CODE_SESSION_ID": "unsaved-session"}

    result = subprocess.run(
        hook_command(REMOTE_URL), env=environ, capture_output=True, text=True, check=False
    )

    assert result.returncode == 1
    assert result.stderr.startswith("Push blocked: no options were saved")


@pytest.fixture
def repository(tmp_path):
    path = tmp_path / "remote.git"
    path.mkdir()
    return path


def test_a_directory_is_a_local_repository(repository):
    assert is_local_repository(str(repository)) is True


def test_a_directory_named_without_its_git_suffix_is_a_local_repository(repository):
    assert is_local_repository(str(repository.with_suffix(""))) is True


def test_a_directory_under_the_home_directory_is_a_local_repository(repository, monkeypatch):
    monkeypatch.setenv("HOME", str(repository.parent))

    assert is_local_repository(f"~/{repository.name}") is True


def test_a_remote_url_is_not_a_local_repository():
    assert is_local_repository("https://host.invalid/owner/remote.git") is False
