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
    "HARNESS_PRIVATE_VALUES": "nothing, Acme Widgets",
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
        ("for acme widgets", "value listed in HARNESS_PRIVATE_VALUES"),
        (TOKEN, "API or private key"),
        (PEM, "API or private key"),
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


def test_another_branch_is_scanned(repo):
    git(repo, "checkout", "-qb", "side")
    commit(repo, "a.txt", TOKEN)
    git(repo, "checkout", "-q", "main")

    assert "in a.txt" in reason(repo, "git push origin side")


def test_a_value_in_a_file_name_is_not_repeated(repo):
    commit(repo, f"{ACCOUNT}.txt", ACCOUNT)

    assert ACCOUNT not in reason(repo)


@pytest.mark.parametrize("command", ["cd work && git push", "git -C work push"])
def test_the_repository_the_command_moves_to_is_scanned(repo, command):
    commit(repo, "a.txt", TOKEN)

    assert "in a.txt" in denial_reason(command, repo.parent, ENVIRON)


@pytest.mark.parametrize("command", ['cd "$DIR" && git push', "git push"])
def test_an_unknown_repository_is_denied(tmp_path, command):
    assert "which repository" in denial_reason(command, tmp_path, ENVIRON)


def test_a_private_file_name_is_found(repo):
    commit(repo, "acme widgets.txt", "clean")

    assert "in a file with a private name" in reason(repo)


def test_a_key_after_an_escaped_newline_is_found(repo):
    commit(repo, "a.txt", "token:\\n" + TOKEN)

    assert reason(repo) is not None


@pytest.mark.parametrize(
    "command",
    [
        "git -C work add -A && git -C work commit -m x && git -C work push",
        "cd work && git commit --allow-empty -m 'how to cd into it' && git push",
        f"cd work && git commit --allow-empty --author='S <{EMAIL}>' -m x && git push",
    ],
)
def test_ordinary_commands_pass_when_nothing_is_private(repo, command):
    assert denial_reason(command, repo.parent, ENVIRON) is None


@pytest.mark.parametrize("command", ["pushd work && git push", "git -c a.b=c -C work push"])
def test_other_ways_of_naming_the_repository_are_scanned(repo, command):
    commit(repo, "a.txt", TOKEN)

    assert "in a.txt" in denial_reason(command, repo.parent, ENVIRON)


def test_the_first_commit_of_a_repository_can_be_pushed(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "a.txt").write_text("fine")

    assert reason(tmp_path, "git add -A && git commit -m x && git push") is None


def test_a_tag_message_written_by_the_same_command_is_scanned(repo):
    command = f"git tag -a v1 -m {ACCOUNT} && git push --tags"

    assert "in the command itself" in reason(repo, command)


def test_commit_in_a_branch_name_does_not_scan_uncommitted_files(repo):
    (repo / "a.txt").write_text(TOKEN)

    assert reason(repo, "git push origin fix/commit-msg") is None


def test_a_config_value_with_a_space_does_not_hide_the_repository(repo):
    commit(repo, "a.txt", TOKEN)
    command = "git -c user.name='Some One' -C work push"

    assert "in a.txt" in denial_reason(command, repo.parent, ENVIRON)


def test_a_resolved_merge_can_be_committed_and_pushed(repo):
    git(repo, "checkout", "-qb", "side")
    commit(repo, "readme.txt", "side")
    git(repo, "checkout", "-q", "main")
    commit(repo, "readme.txt", "main")
    subprocess.run(["git", "-C", str(repo), "merge", "side"], capture_output=True, check=False)
    (repo / "readme.txt").write_text("both")

    assert reason(repo, "git add -A && git commit -m x && git push") is None


class TestCommitAndPushInOneCommand:
    COMMAND = "git add -A && git commit -m x && git push"

    def test_passes_when_nothing_is_private(self, repo):
        (repo / "a.txt").write_text("fine")

        assert reason(repo, self.COMMAND) is None

    @pytest.mark.parametrize("staged", [True, False])
    def test_scans_the_files_the_commit_could_take(self, repo, staged):
        (repo / "a.txt").write_text(TOKEN)
        if staged:
            git(repo, "add", "a.txt")

        assert "in a.txt" in reason(repo, self.COMMAND)

    def test_scans_the_message_in_the_command(self, repo):
        command = f"git commit --allow-empty -m '{ACCOUNT}' && git push"

        assert "in the command itself" in reason(repo, command)

    def test_uncommitted_files_do_not_block_a_plain_push(self, repo):
        (repo / "a.txt").write_text(TOKEN)

        assert reason(repo) is None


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
