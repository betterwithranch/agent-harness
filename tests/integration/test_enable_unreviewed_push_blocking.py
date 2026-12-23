import json
import os
import subprocess

import pytest
from hook_process import HookProcess

import enable_unreviewed_push_blocking
from review_policy import REQUIRED_SKILLS


@pytest.fixture
def isolated_environ():
    inherited = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("GIT_", "CLAUDE_"))
    }
    return inherited | {
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Someone",
        "GIT_AUTHOR_EMAIL": "someone@example.invalid",
        "GIT_COMMITTER_NAME": "Someone",
        "GIT_COMMITTER_EMAIL": "someone@example.invalid",
    }


@pytest.fixture
def work_tree(tmp_path, isolated_environ):
    remote_path = tmp_path / "remote.git"
    work_tree_path = tmp_path / "work"
    for git_arguments in (
        ("init", "-q", "--bare", str(remote_path)),
        ("init", "-q", "-b", "main", str(work_tree_path)),
        ("-C", str(work_tree_path), "remote", "add", "origin", str(remote_path)),
        ("-C", str(work_tree_path), "commit", "-q", "--allow-empty", "-m", "first"),
    ):
        subprocess.run(["git", *git_arguments], env=isolated_environ, check=True)
    return work_tree_path


@pytest.fixture
def env_file_path(tmp_path):
    return tmp_path / "env.sh"


@pytest.fixture
def started_session(isolated_environ, plugin_environ, env_file_path):
    environ = isolated_environ | plugin_environ | {"CLAUDE_ENV_FILE": str(env_file_path)}
    HookProcess(enable_unreviewed_push_blocking, environ).run({}).check_returncode()


@pytest.fixture
def run_in_session_shell(isolated_environ, env_file_path, work_tree):
    def run(command, **variables):
        return subprocess.run(
            ["bash", "-c", f". '{env_file_path}'\n{command}"],
            cwd=work_tree,
            env=isolated_environ | {"CLAUDE_CODE_SESSION_ID": "a-session"} | variables,
            capture_output=True,
            text=True,
            check=False,
        )

    return run


@pytest.mark.usefixtures("started_session")
def test_blocks_a_push_until_every_required_skill_ran(run_in_session_shell, tmp_path):
    blocked_push = run_in_session_shell("git push origin main")

    assert blocked_push.returncode == 1
    assert "Before pushing, run" in blocked_push.stderr

    run_counts_path = tmp_path / "review-gate" / "a-session.json"
    run_counts_path.parent.mkdir()
    run_counts_path.write_text(json.dumps(dict.fromkeys(REQUIRED_SKILLS, 1)))

    assert run_in_session_shell("git push origin main").returncode == 0


@pytest.mark.usefixtures("started_session")
def test_keeps_the_git_config_entries_already_in_the_environment(run_in_session_shell):
    result = run_in_session_shell(
        "git config get example.key; git config get hook.block-unreviewed-push.event",
        GIT_CONFIG_COUNT="1",
        GIT_CONFIG_KEY_0="example.key",
        GIT_CONFIG_VALUE_0="kept",
    )

    assert result.stdout == "kept\npre-push\n"
