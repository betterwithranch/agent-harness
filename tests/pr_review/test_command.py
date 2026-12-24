import subprocess
from unittest.mock import Mock

import pytest
from command import Command
from diff_error import DiffError


@pytest.fixture
def run_program(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    return run


def test_returns_the_output_without_surrounding_whitespace(run_program):
    run_program.return_value = subprocess.CompletedProcess("git", 0, stdout="main\n")

    assert Command("git")("branch") == "main"


def test_a_failed_commands_error_has_no_url_credentials(run_program):
    run_program.return_value = subprocess.CompletedProcess(
        "git", 1, stderr="no access to https://user:secret@example.com/octo/app\n"
    )

    with pytest.raises(DiffError) as error:
        Command("git")("ls-remote", "https://user:secret@example.com/octo/app")

    assert str(error.value) == (
        "`git ls-remote https://example.com/octo/app` failed: "
        "no access to https://example.com/octo/app"
    )
