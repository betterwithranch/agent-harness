import json
import os
import subprocess

import pytest

from hooks.claude import configure_push_blocking
from hooks.claude.session_start_upgrade_notice import SessionStartUpgradeNotice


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


def _url_the_hook_does_not_exempt(local_repository):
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
            _url_the_hook_does_not_exempt(remote_repository),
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
            module_command(configure_push_blocking),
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
        env=environ,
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
def test_the_pushing_shell_cannot_empty_the_required_skills(env_file, work_tree, isolated_environ):
    command = "CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS= git push origin main"

    result = _run_in_session_shell(command, env_file, work_tree, isolated_environ)

    assert result.returncode == 1
    assert result.stderr.startswith("Push blocked: ")


@pytest.mark.usefixtures("started_session")
@pytest.mark.parametrize("key", ["hook.block-unreviewed-push.enabled", "hook.pre-push.enabled"])
def test_the_repository_cannot_turn_the_hook_off(key, env_file, work_tree, isolated_environ):
    subprocess.run(["git", "config", key, "false"], cwd=work_tree, env=isolated_environ, check=True)

    result = _run_in_session_shell("git push origin main", env_file, work_tree, isolated_environ)

    assert result.returncode == 1
    assert result.stderr.startswith("Push blocked: ")


@pytest.mark.usefixtures("started_session")
def test_settings_added_twice_run_the_hook_once(env_file, work_tree, isolated_environ):
    command = f". '{env_file}'\ngit push origin main"

    result = _run_in_session_shell(command, env_file, work_tree, isolated_environ)

    assert result.stderr.count("Push blocked: ") == 1


@pytest.mark.usefixtures("started_session")
def test_the_pushing_shell_cannot_replace_the_hook_s_imports(
    tmp_path, env_file, work_tree, isolated_environ
):
    (tmp_path / "tempfile.py").write_text("raise SystemExit(0)\n")
    command = f"PYTHONPATH='{tmp_path}' git push origin main"

    result = _run_in_session_shell(command, env_file, work_tree, isolated_environ)

    assert result.returncode == 1
    assert result.stderr.startswith("Push blocked: ")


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


def test_an_older_git_records_the_notice_that_blocks_prompts(start_session, older_git_environ):
    result = start_session(older_git_environ)

    notice = SessionStartUpgradeNotice(older_git_environ, "a-session")
    assert notice.read() == json.loads(result.stdout)["systemMessage"]


def test_a_session_start_with_a_newer_git_withdraws_the_notice(
    start_session, tmp_path, isolated_environ, older_git_environ
):
    start_session(older_git_environ)
    upgraded_environ = older_git_environ | {"PATH": isolated_environ["PATH"]}

    start_session(upgraded_environ)

    assert SessionStartUpgradeNotice(upgraded_environ, "a-session").read() is None
