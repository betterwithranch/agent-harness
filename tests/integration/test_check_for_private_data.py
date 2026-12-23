import os
import subprocess
import sys

import pytest

import check_for_private_data

ACCOUNT_EMAIL = "someone@example.invalid"


@pytest.fixture
def run_check_on_outgoing_file(tmp_path, monkeypatch):
    def run(content):
        batch_output_path = tmp_path / "batch_output"
        batch_output_path.write_text(f"1111111111 blob {len(content)} notes.txt\n{content}\n")
        fake_git_path = tmp_path / "git"
        fake_git_path.write_text(
            f'#!/bin/sh\nif [ "$1" = cat-file ]; then cat "{batch_output_path}"; fi\n'
        )
        fake_git_path.chmod(0o755)
        monkeypatch.setenv("PATH", str(tmp_path), prepend=os.pathsep)
        monkeypatch.setenv("CLAUDE_CODE_USER_EMAIL", ACCOUNT_EMAIL)
        return subprocess.run(
            [sys.executable, check_for_private_data.__file__, "origin", "a-remote-url"],
            input=f"refs/heads/main {'a' * 40} refs/heads/main {'b' * 40}\n",
            capture_output=True,
            text=True,
            check=False,
        )

    return run


def test_fails_without_printing_the_private_value(run_check_on_outgoing_file):
    result = run_check_on_outgoing_file(f"mail {ACCOUNT_EMAIL}")

    assert result.returncode == 1
    assert "- account email in notes.txt" in result.stderr
    assert ACCOUNT_EMAIL not in result.stderr


def test_allows_a_push_with_no_private_data(run_check_on_outgoing_file):
    result = run_check_on_outgoing_file("nothing private")

    assert (result.returncode, result.stderr) == (0, "")
