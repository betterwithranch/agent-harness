import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import CUSTOMER, EMAIL, SESSION, TOKEN, bare_repository, commit, git

ROOT = Path(__file__).resolve().parents[2]
MARKER = "made-up-marker"


class Session:
    def __init__(self, tmp_path, environ=()):
        self.env_file = tmp_path / "env.sh"
        self.data = tmp_path / "plugin data"
        self.environ = {
            **os.environ,
            "CLAUDE_ENV_FILE": str(self.env_file),
            "CLAUDE_PLUGIN_DATA": str(self.data),
            "AGENT_HARNESS_PRIVATE_VALUES": CUSTOMER,
            "CLAUDE_CODE_USER_EMAIL": EMAIL,
            **dict(environ),
        }
        self.started = self.hook("push_checks/install.py", {})

    def hook(self, script, payload):
        result = subprocess.run(
            [sys.executable, str(ROOT / script)],
            input=json.dumps({"session_id": SESSION, **payload}),
            env=self.environ,
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout or "null")

    def review(self):
        for skill in ("code-review", "pr-review"):
            payload = {"hook_event_name": "UserPromptExpansion", "command_name": skill}
            self.hook("review_gate/hook.py", payload)

    def run(self, repo, command):
        return subprocess.run(
            ["bash", "-c", f". '{self.env_file}'\n{command}"],
            cwd=repo,
            env=self.environ,
            capture_output=True,
            text=True,
            check=False,
        )


@pytest.fixture
def session(tmp_path):
    return Session(tmp_path)


def test_a_clean_reviewed_push_goes_through(session, repo, remote):
    commit(repo, "a.txt", "fine")
    session.review()

    assert session.run(repo, "git push origin main").returncode == 0
    assert git(remote, "log", "--format=%s", "-1", "main") == "change\n"


@pytest.mark.parametrize(
    "command",
    [
        "git push origin main",
        "bash -c 'git push origin main'",
        "p=push; git $p origin main",
        "git -c core.hooksPath=/dev/null push origin main",
    ],
)
def test_a_key_is_stopped_however_the_push_is_written(session, repo, command):
    commit(repo, "a.txt", TOKEN)
    session.review()

    result = session.run(repo, command)

    assert result.returncode != 0
    assert "API or private key" in result.stderr
    assert TOKEN not in result.stderr


def test_no_private_value_is_written_to_disk(session):
    stored = [path for path in session.data.rglob("*") if path.is_file()]
    written = "".join(path.read_text() for path in [session.env_file, *stored])

    assert stored
    assert CUSTOMER not in written
    assert EMAIL not in written


@pytest.mark.parametrize("value", [CUSTOMER, EMAIL])
def test_a_private_value_is_stopped(session, repo, value):
    commit(repo, "a.txt", f"for {value}")
    session.review()

    result = session.run(repo, "git push origin main")

    assert "Push blocked: it would publish private data." in result.stderr
    assert value not in result.stderr


def test_a_uuid_does_not_stop_a_push(session, repo):
    record = {"type": "user", "sessionId": "55555555-6666-7777-8888-999999999999"}
    commit(repo, "history.jsonl", json.dumps(record))
    session.review()

    assert session.run(repo, "git push origin main").returncode == 0


def test_an_unreviewed_push_is_stopped(session, repo):
    commit(repo, "a.txt", "fine")

    result = session.run(repo, "git push origin main")

    assert "Before pushing, run /code-review, /pr-review" in result.stderr


def test_the_repository_keeps_its_own_hook(session, repo):
    hook = repo / ".git" / "hooks" / "pre-push"
    hook.write_text("#!/bin/sh\necho the repository hook ran >&2\nexit 1\n")
    hook.chmod(0o755)
    commit(repo, "a.txt", "fine")
    session.review()

    assert "the repository hook ran" in session.run(repo, "git push origin main").stderr


def test_adds_to_the_git_configuration_already_there(tmp_path, repo):
    existing = {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "user.signingkey",
        "GIT_CONFIG_VALUE_0": "kept",
    }
    session = Session(tmp_path, existing)

    result = session.run(repo, "git config user.signingkey; git config hook.agent-harness.event")

    assert result.stdout == "kept\npre-push\n"


def test_a_push_to_a_local_directory_is_not_checked(session, repo, tmp_path):
    other = bare_repository(tmp_path / "other.git")
    commit(repo, "a.txt", TOKEN)

    assert session.run(repo, f"git push '{other}' main").returncode == 0


def fake_old_git(directory):
    (directory / "git").write_text(
        "#!/bin/sh\n"
        'case "$*" in *version) echo "git version 2.30.0";; '
        f'*) exec {shutil.which("git")} "$@";; esac\n'
    )
    (directory / "git").chmod(0o755)


def path_with_only_git(tmp_path):
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "git").symlink_to(shutil.which("git"))
    return f"{tools}:/bin"


def shown_to_the_user(session):
    output = session.hook("push_checks/notify.py", {})
    return output and output["systemMessage"]


def test_a_missing_scanner_stops_the_push_and_the_user_is_told(session, repo, tmp_path):
    commit(repo, "a.txt", "fine")
    session.review()

    result = session.run(repo, f"PATH='{path_with_only_git(tmp_path)}' git push origin main")

    assert result.returncode != 0
    assert "`betterleaks` is not on PATH" in result.stderr
    assert "`betterleaks` is not on PATH" in shown_to_the_user(session)
    assert shown_to_the_user(session) is None


def test_a_session_starting_without_the_scanner_tells_the_user(tmp_path):
    tools = path_with_only_git(tmp_path)

    session = Session(tmp_path, {"PATH": tools})

    assert "install-prerequisites.sh" in session.started["systemMessage"]
    assert "`betterleaks`" in session.started["hookSpecificOutput"]["additionalContext"]


def test_both_missing_tools_are_told_in_one_message(tmp_path, repo):
    tools = tmp_path / "bare"
    tools.mkdir()
    fake_old_git(tools)

    session = Session(tmp_path, {"PATH": f"{tools}:/bin"})

    message = session.started["systemMessage"]
    assert message.count("Pushes from this session are refused") == 1
    assert "git is older than 2.54" in message
    assert "`betterleaks`" in message


def test_a_session_with_everything_it_needs_starts_silently(session):
    assert session.started is None


def test_the_guard_passes_a_plain_push_after_setup(session):
    assert session.hook("push_checks/guard.py", {"tool_input": {"command": "git push"}}) is None


def test_the_guard_denies_a_push_in_a_session_that_was_not_set_up(session):
    payload = {"session_id": "other", "tool_input": {"command": "git push"}}

    output = session.hook("push_checks/guard.py", payload)

    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "weren't set up" in output["systemMessage"]


def test_an_unreachable_destination_stops_the_push_without_a_traceback(session, repo):
    commit(repo, "a.txt", "fine")
    hook = session.run(repo, "git config hook.agent-harness.command").stdout.strip()

    ref = f"refs/heads/main $(git rev-parse HEAD) refs/heads/main {'0' * 40}"

    url = f"https://name:{MARKER}@host.invalid/r"

    result = session.run(repo, f'echo "{ref}" | {hook} origin {url}')

    assert result.returncode != 0
    assert "`git ls-remote` exited with status" in result.stderr
    assert MARKER not in result.stderr


@pytest.mark.parametrize(
    "settings",
    [
        ["hook.pre-push.enabled=false"],
        ["hook.agent-harness.enabled=false", "hook.agent-harness.event="],
    ],
)
def test_no_stored_setting_turns_the_hook_off(session, repo, settings):
    commit(repo, "a.txt", TOKEN)
    for setting in settings:
        git(repo, "config", *setting.split("="))

    assert session.run(repo, "git push origin main").returncode != 0


def test_file_names_in_a_first_commit_are_checked_whatever_git_log_shows(session, repo, tmp_path):
    git(repo, "config", "log.showroot", "false")
    git(repo, "checkout", "-q", "--orphan", "fresh")
    git(repo, "rm", "-qrf", ".")
    commit(repo, f"{CUSTOMER}.txt", "clean")
    session.review()

    result = session.run(repo, "git push origin fresh")

    assert (
        "value listed in AGENT_HARNESS_PRIVATE_VALUES in a file with a private name"
        in result.stderr
    )


def test_signed_commits_are_checked_when_git_log_shows_signatures(session, repo, tmp_path):
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    public_key = (tmp_path / "key.pub").read_text()
    (tmp_path / "signers").write_text(f"{EMAIL} {public_key}")
    for name, value in (
        ("gpg.format", "ssh"),
        ("gpg.ssh.allowedSignersFile", str(tmp_path / "signers")),
        ("user.signingkey", str(key)),
        ("commit.gpgsign", "true"),
        ("log.showSignature", "true"),
    ):
        git(repo, "config", name, value)
    commit(repo, "a.txt", "fine")
    session.review()

    assert session.run(repo, "git push origin main").returncode == 0


def test_a_long_file_name_that_is_not_utf8_is_checked(session, repo):
    (repo / "a.txt").write_text(TOKEN)
    os.rename(repo / "a.txt", os.fsencode(repo) + b"/" + b"\xff" * 200)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "change")

    result = session.run(repo, "git push origin main")

    assert "API or private key" in result.stderr
    assert "Traceback" not in result.stderr


def test_an_old_git_refuses_every_push_and_the_user_is_told(tmp_path, repo):
    tools = tmp_path / "old"
    tools.mkdir()
    fake_old_git(tools)
    session = Session(tmp_path, {"PATH": f"{tools}:{os.environ['PATH']}"})
    commit(repo, "a.txt", "fine")

    result = session.run(repo, "bash -c 'git push origin main'")

    assert "git is older than 2.54" in session.started["systemMessage"]
    assert "git is older than 2.54" in result.stderr
    assert "git is older than 2.54" in shown_to_the_user(session)


def test_a_session_that_fails_to_set_up_again_is_not_taken_as_set_up(session):
    del session.environ["CLAUDE_ENV_FILE"]
    with pytest.raises(subprocess.CalledProcessError):
        session.hook("push_checks/install.py", {})

    output = session.hook("push_checks/guard.py", {"tool_input": {"command": "git push"}})

    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
