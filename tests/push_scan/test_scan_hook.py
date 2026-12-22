"""Run the check against real repositories. Every private value here is made up."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from scan_hook import denial_reason

EMAIL = "someone@example.invalid"
ACCOUNT = "00000000-1111-2222-3333-444444444444"
ENVIRON = {
    "CLAUDE_CODE_USER_EMAIL": EMAIL,
    "CLAUDE_CODE_ACCOUNT_UUID": ACCOUNT,
    "CLAUDE_PLUGIN_OPTION_PRIVATE_VALUES": "nothing, Acme Widgets",
}
# Assembled here so that this file doesn't trip the check itself.
TOKEN = "ghp_" + "a" * 36
PEM = "-----BEGIN " + "PRIVATE KEY-----\n" + "A" * 64
TRANSCRIPT = json.dumps({"type": "user", "sessionId": "made-up"}) + "\n"


def git(directory, *arguments):
    subprocess.run(["git", "-C", str(directory), *arguments], check=True, capture_output=True)


def commit(repo, name, content, message="change"):
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(content)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Someone")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", EMAIL)
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    git(work, "remote", "add", "origin", str(remote))
    commit(work, "readme.txt", "hello")
    git(work, "push", "-qu", "origin", "main")
    return work


def reason(repo, command="git push"):
    return denial_reason(command, repo, ENVIRON)


@pytest.mark.parametrize(
    ("content", "kind"),
    [
        (EMAIL.upper(), "account email"),
        (f"id={ACCOUNT}", "account ID"),
        ("for acme widgets", "value listed in private_values"),
        ("token:\\n" + TOKEN, "API or private key"),
        (json.dumps({"key": PEM}), "API or private key"),
        (TRANSCRIPT, "session transcript"),
    ],
)
def test_each_kind_is_named_without_its_value(repo, content, kind):
    commit(repo, "a.txt", content)

    message = reason(repo)

    assert f"- {kind} in a.txt" in message
    assert content.strip() not in message


@pytest.mark.parametrize(
    ("name", "content"),
    [("a.txt", "test@myaccount.invalid"), ("evals/a/history.jsonl", TRANSCRIPT)],
)
def test_clean_commits_pass_despite_the_author_email(repo, name, content):
    commit(repo, name, content)

    assert reason(repo) is None


def test_a_file_deleted_in_a_later_commit_is_still_found(repo):
    commit(repo, "a.txt", TOKEN)
    git(repo, "rm", "-q", "a.txt")
    git(repo, "commit", "-qm", "remove")

    assert "in a.txt" in reason(repo)


def test_a_commit_message_is_scanned(repo):
    commit(repo, "a.txt", "fine", message=f"for {ACCOUNT}")

    assert "account ID in the message of commit" in reason(repo)


def test_a_value_in_a_file_name_is_found_and_not_repeated(repo):
    commit(repo, f"{ACCOUNT}.txt", "clean")

    message = reason(repo)

    assert "account ID in a file with a private name" in message
    assert ACCOUNT not in message


@pytest.mark.parametrize("command", ["git stash push", "git log --grep push", "echo 'git push'"])
def test_a_command_that_does_not_push_passes(repo, command):
    commit(repo, "a.txt", TOKEN)

    assert reason(repo, command) is None


@pytest.mark.parametrize("command", ["cd work && git push", "git -c a.b=c -C work push"])
def test_the_repository_the_command_names_is_scanned(repo, command):
    commit(repo, "a.txt", TOKEN)

    assert "in a.txt" in denial_reason(command, repo.parent, ENVIRON)


@pytest.mark.parametrize("command", ["cd x && cd dirty && git push", "cd x && git -C dirty push"])
def test_successive_directory_changes_are_followed(repo, command):
    commit(repo, "a.txt", TOKEN)
    nested = repo.parent / "x" / "dirty"
    nested.parent.mkdir()
    repo.rename(nested)

    assert "in a.txt" in denial_reason(command, repo.parent, ENVIRON)


@pytest.mark.parametrize(
    "command",
    ["git log --grep commit && git push", "git show commit && git push", "git push origin commit"],
)
def test_the_word_commit_alone_is_not_a_commit(repo, command):
    assert reason(repo, command) is None


def test_a_push_from_no_known_repository_is_denied(tmp_path):
    assert "which repository" in denial_reason('cd "$DIR" && git push', tmp_path, ENVIRON)


def test_committing_and_pushing_in_one_command_is_denied(repo):
    assert "Commit first" in reason(repo, "git add -A && git commit -m x && git push")


def test_the_hook_denies_over_stdin_and_stdout(repo):
    commit(repo, "a.txt", TOKEN)
    hook = Path(__file__).resolve().parents[2] / "push_scan" / "scan_hook.py"
    payload = {"cwd": str(repo), "tool_input": {"command": "git push"}}

    result = subprocess.run(
        [sys.executable, str(hook)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )

    assert json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
