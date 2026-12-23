import os
import subprocess
import sys

import pytest

import check_for_personal_details

ACCOUNT_EMAIL = "someone@example.invalid"
PROFILE_NAME = "Someone Example"


@pytest.fixture
def run_check(tmp_path, monkeypatch):
    def install(name, script):
        fake_path = tmp_path / name
        fake_path.write_text(f"#!/bin/sh\n{script}\n")
        fake_path.chmod(0o755)

    def run(remote_url, private_answer):
        install("git", f"echo '+{PROFILE_NAME} <{ACCOUNT_EMAIL}>'")
        install("gh", f'case "$2" in user) echo "{PROFILE_NAME}" ;; *) {private_answer} ;; esac')
        monkeypatch.setenv("PATH", str(tmp_path), prepend=os.pathsep)
        monkeypatch.setenv("CLAUDE_CODE_USER_EMAIL", ACCOUNT_EMAIL)
        return subprocess.run(
            [sys.executable, check_for_personal_details.__file__, "origin", remote_url],
            input=f"refs/heads/main {'a' * 40} refs/heads/main {'b' * 40}\n",
            capture_output=True,
            text=True,
            check=False,
        )

    return run


@pytest.mark.parametrize(
    ("remote_url", "private_answer"),
    [
        ("https://github.com/someone/public.git", "echo false"),
        ("https://github.com/someone/unseen", "echo 'Not Found'; exit 1"),
        ("../a-local-repository", "echo true"),
    ],
)
def test_fails_without_printing_the_details_unless_the_repository_is_private(
    run_check, remote_url, private_answer
):
    result = run_check(remote_url, private_answer)

    assert result.returncode == 1
    assert "your account email and full name" in result.stderr
    assert ACCOUNT_EMAIL not in result.stderr
    assert PROFILE_NAME not in result.stderr


@pytest.mark.parametrize(
    "remote_url",
    ["https://github.com/someone/private", "git@github.com:someone/private.git"],
)
def test_allows_a_push_to_a_private_repository(run_check, remote_url):
    result = run_check(remote_url, "echo true")

    assert (result.returncode, result.stderr) == (0, "")
