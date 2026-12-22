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
ENVIRON = {"CLAUDE_CODE_USER_EMAIL": EMAIL, "CLAUDE_CODE_ACCOUNT_UUID": ACCOUNT}
# Assembled here so that this file doesn't trip the check itself.
TOKEN = "ghp_" + "a" * 36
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


def reason(repo, command="git push", environ=ENVIRON):
    return denial_reason(command, repo, environ)


class TestAllowed:
    def test_clean_commits_pass_despite_the_author_email(self, repo):
        commit(repo, "a.txt", "test@myaccount.invalid")

        assert reason(repo) is None

    def test_eval_history_is_not_a_transcript(self, repo):
        commit(repo, "evals/a/history.jsonl", TRANSCRIPT)

        assert reason(repo) is None

    def test_what_the_remote_already_has_is_not_rescanned(self, repo):
        commit(repo, "a.txt", TOKEN)
        git(repo, "push", "-q")

        assert reason(repo) is None

    @pytest.mark.parametrize(
        "command",
        ["git log --grep push", "git status", "cat > notes <<'END'\ngit push\nEND"],
    )
    def test_a_command_without_a_push_passes(self, repo, command):
        commit(repo, "a.txt", TOKEN)

        assert reason(repo, command) is None


class TestBlocked:
    @pytest.mark.parametrize(
        ("content", "kind"),
        [
            (EMAIL.upper(), "account email"),
            (f"id={ACCOUNT}", "account ID"),
            (TOKEN, "GitHub token"),
            (TRANSCRIPT, "session transcript"),
        ],
    )
    def test_each_kind_is_named_without_its_value(self, repo, content, kind):
        commit(repo, "a.txt", content)

        message = reason(repo)

        assert f"- {kind} in a.txt" in message
        assert content.strip() not in message

    def test_a_listed_value_is_blocked(self, repo):
        commit(repo, "a.txt", "Acme Widgets")

        message = reason(repo, environ={"HARNESS_PRIVATE_VALUES": "nothing, acme widgets"})

        assert "HARNESS_PRIVATE_VALUES" in message

    def test_a_file_deleted_in_a_later_commit_is_still_found(self, repo):
        commit(repo, "a.txt", TOKEN)
        git(repo, "rm", "-q", "a.txt")
        git(repo, "commit", "-qm", "remove")

        assert "GitHub token in a.txt" in reason(repo)

    def test_a_commit_message_is_scanned(self, repo):
        commit(repo, "a.txt", "fine", message=f"for {ACCOUNT}")

        assert "account ID in the message of commit" in reason(repo)

    def test_a_value_in_a_file_name_is_not_repeated(self, repo):
        commit(repo, f"{ACCOUNT}.txt", "fine")

        message = reason(repo)

        assert "account ID" in message
        assert ACCOUNT not in message

    @pytest.mark.parametrize(
        "command",
        [
            "git push -u origin side 2>&1 | tail -3",
            "git push origin side:main",
            "git push --all",
            'git push origin "$BRANCH"',
        ],
    )
    def test_the_pushed_branch_is_scanned_when_it_is_not_checked_out(self, repo, command):
        git(repo, "checkout", "-qb", "side")
        commit(repo, "a.txt", TOKEN)
        git(repo, "checkout", "-q", "main")

        assert "GitHub token" in reason(repo, command)

    @pytest.mark.parametrize("command", ["cd work && git push", "git -C work push"])
    def test_the_repository_the_command_moves_to_is_scanned(self, repo, command):
        commit(repo, "a.txt", TOKEN)

        assert "GitHub token" in denial_reason(command, repo.parent, ENVIRON)

    @pytest.mark.parametrize(
        "command", ["git commit -am x && git push", "cd nowhere && git push", "git push 'oops"]
    )
    def test_a_push_that_cannot_be_checked_is_denied(self, repo, command):
        assert reason(repo, command) is not None


@pytest.mark.parametrize(
    "command",
    [
        "timeout 60 git push",
        "if true; then git push; fi",
        "# don't skip\ngit push\n# can't stop",
        "git push # publish",
        "cat <<<done\ngit push\ndone",
        "(cd /tmp && ls); git push",
        "git branch --show-current && git push",
    ],
)
def test_a_wrapped_or_commented_push_is_scanned(repo, command):
    commit(repo, "a.txt", TOKEN)

    assert "GitHub token in a.txt" in reason(repo, command)


def test_a_non_ascii_value_is_found_in_any_case(repo):
    commit(repo, "a.txt", "ÉLODIE")

    assert reason(repo, environ={"HARNESS_PRIVATE_VALUES": "Élodie"}) is not None


def test_a_key_with_escaped_line_breaks_is_found(repo):
    key = "-----BEGIN " + "PRIVATE KEY-----\n" + "A" * 64
    commit(repo, "a.json", json.dumps({"key": key}))

    assert "private key" in reason(repo)


def test_a_private_new_name_for_pushed_content_is_found(repo):
    git(repo, "mv", "readme.txt", "acme.txt")
    git(repo, "commit", "-qm", "rename")

    assert reason(repo, environ={"HARNESS_PRIVATE_VALUES": "acme"}) is not None


def test_a_private_branch_name_is_found(repo):
    git(repo, "checkout", "-qb", "acme-fix")

    message = reason(repo, "git push -u origin acme-fix", {"HARNESS_PRIVATE_VALUES": "acme"})

    assert "name of a branch or tag" in message
    assert "acme-fix" not in message


def test_a_private_branch_pushed_as_head_is_found(repo):
    git(repo, "checkout", "-qb", "acme-fix")

    environ = {"HARNESS_PRIVATE_VALUES": "acme"}

    assert reason(repo, "git push origin HEAD", environ) is not None


def test_a_file_from_a_merged_branch_is_found(repo):
    git(repo, "checkout", "-qb", "side")
    commit(repo, "a.txt", TOKEN)
    git(repo, "checkout", "-q", "main")
    commit(repo, "b.txt", "fine")
    git(repo, "merge", "-q", "--no-ff", "side", "-m", "merge")

    assert "GitHub token in a.txt" in reason(repo)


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
