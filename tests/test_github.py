import os
import shutil
import subprocess
from unittest.mock import Mock

import pytest

from github import fetch_profile_name, is_private_repository


@pytest.fixture
def answer_gh(monkeypatch):
    def answer(output, exit_code=0):
        run = Mock(return_value=subprocess.CompletedProcess("gh", exit_code, stdout=output))
        monkeypatch.setattr(shutil, "which", Mock(return_value="gh"))
        monkeypatch.setattr(subprocess, "run", run)
        return run

    return answer


def test_asks_gh_about_the_repository_at_the_remote_url(answer_gh):
    run = answer_gh("true\n")

    is_private_repository("a-remote-url")

    run.assert_called_once_with(
        ["gh", "api", "repos/{owner}/{repo}", "--jq", ".private"],
        env={**os.environ, "GH_REPO": "a-remote-url"},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(("output", "is_private"), [("true\n", True), ("false\n", False)])
def test_reads_whether_the_repository_is_private(answer_gh, output, is_private):
    answer_gh(output)

    assert is_private_repository("https://github.com/someone/a-repository") is is_private


def test_does_not_take_a_repository_github_cannot_answer_for_as_private(answer_gh):
    answer_gh("true", exit_code=1)

    assert not is_private_repository("https://github.com/someone/a-repository")


def test_fetches_the_profile_name(answer_gh):
    answer_gh("Someone Example\n")

    assert fetch_profile_name() == "Someone Example"


def test_fetches_no_profile_name_without_gh(monkeypatch):
    monkeypatch.setattr(shutil, "which", Mock(return_value=None))

    assert fetch_profile_name() == ""
