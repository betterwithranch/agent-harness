import json
import os
import subprocess

import pytest

from hooks.claude import register_pre_push_hook


@pytest.fixture
def isolated_environ(tmp_path):
    inherited_environ = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("GIT_", "CLAUDE_"))
    }
    git_identity = {f"GIT_{role}_NAME": "Someone" for role in ("AUTHOR", "COMMITTER")}
    git_identity |= {f"GIT_{role}_EMAIL": "a@example.invalid" for role in ("AUTHOR", "COMMITTER")}
    return {
        **inherited_environ,
        **git_identity,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(tmp_path),
    }


def _non_local_url(local_repository):
    return f"ext::git %s {local_repository}"


@pytest.fixture
def work_tree(tmp_path, isolated_environ):
    remote_repository = tmp_path / "remote.git"
    path = tmp_path / "work"
    for arguments in (
        ("init", "-q", "--bare", str(remote_repository)),
        ("init", "-q", "-b", "main", str(path)),
        ("-C", str(path), "config", "protocol.ext.allow", "always"),
        (
            "-C",
            str(path),
            "remote",
            "add",
            "origin",
            _non_local_url(remote_repository),
        ),
        ("-C", str(path), "commit", "-q", "--allow-empty", "-m", "first"),
    ):
        subprocess.run(["git", *arguments], env=isolated_environ, check=True)
    return path


@pytest.fixture
def env_file(tmp_path):
    return tmp_path / "env.sh"


@pytest.fixture
def start_session(module_command):
    def start(environ):
        return subprocess.run(
            module_command(register_pre_push_hook),
            input=json.dumps({"session_id": "a-session"}),
            env=environ,
            capture_output=True,
            text=True,
            check=False,
        )

    return start


def _run_in_session_shell(command, env_file, work_tree, environ):
    return subprocess.run(
        ["bash", "-c", f". '{env_file}'\n{command}"],
        cwd=work_tree,
        env=environ | {"CLAUDE_CODE_SESSION_ID": "a-session"},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def started_session(start_session, tmp_path, isolated_environ, env_file):
    start_session(
        isolated_environ
        | {"CLAUDE_ENV_FILE": str(env_file), "CLAUDE_PLUGIN_DATA": str(tmp_path / "plugin data")}
    ).check_returncode()


@pytest.mark.usefixtures("started_session")
def test_git_blocks_an_unreviewed_push_using_the_session_start_settings(
    env_file, work_tree, isolated_environ
):
    result = _run_in_session_shell("git push origin main", env_file, work_tree, isolated_environ)

    assert result.returncode == 1
    assert result.stderr.startswith("Push blocked: ")


@pytest.mark.usefixtures("started_session")
def test_settings_added_twice_run_the_hook_once(env_file, work_tree, isolated_environ):
    command = f". '{env_file}'\ngit push origin main"

    result = _run_in_session_shell(command, env_file, work_tree, isolated_environ)

    assert result.stderr.count("Push blocked: ") == 1


def test_a_push_requires_the_skills_set_for_the_session(
    start_session, tmp_path, env_file, work_tree, isolated_environ
):
    start_session(
        isolated_environ
        | {
            "CLAUDE_ENV_FILE": str(env_file),
            "CLAUDE_PLUGIN_DATA": str(tmp_path / "plugin data"),
            "CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS": "simplify",
        }
    ).check_returncode()

    result = _run_in_session_shell("git push origin main", env_file, work_tree, isolated_environ)

    assert result.returncode == 1
    assert "run /simplify in this session" in result.stderr


@pytest.fixture
def older_git_environ(tmp_path, isolated_environ, create_fake_git, env_file):
    search_path = f"{create_fake_git('git version 2.43.0')}{os.pathsep}{os.environ['PATH']}"
    return isolated_environ | {
        "CLAUDE_ENV_FILE": str(env_file),
        "CLAUDE_PLUGIN_DATA": str(tmp_path / "plugin data"),
        "PATH": search_path,
    }


def test_an_older_git_shows_that_an_upgrade_is_required(start_session, older_git_environ):
    result = start_session(older_git_environ)

    assert result.returncode == 0
    assert result.stderr == ""
    message = json.loads(result.stdout)["systemMessage"]
    assert message.startswith("Upgrade required: ")


def test_an_older_git_leaves_the_env_file_unwritten(start_session, env_file, older_git_environ):
    start_session(older_git_environ)

    assert not env_file.exists()
