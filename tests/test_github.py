import shutil
import subprocess

import pytest

from github import is_private_repository, read_profile_name


@pytest.fixture
def answer_gh(monkeypatch):
    commands = []

    def answer(output, exit_code=0):
        def run(command, **options):
            commands.append(command)
            return subprocess.CompletedProcess(command, exit_code, stdout=output)

        monkeypatch.setattr(shutil, "which", lambda name: name)
        monkeypatch.setattr(subprocess, "run", run)
        return commands

    return answer


@pytest.mark.parametrize(
    "remote_url",
    ["https://github.com/someone/a-repository", "git@github.com:someone/a-repository.git"],
)
def test_asks_about_the_repository_the_url_names(answer_gh, remote_url):
    commands = answer_gh("true\n")

    is_private_repository(remote_url)

    assert commands == [["gh", "api", "repos/someone/a-repository", "--jq", ".private"]]


@pytest.mark.parametrize(("output", "is_private"), [("true\n", True), ("false\n", False)])
def test_reads_whether_the_repository_is_private(answer_gh, output, is_private):
    answer_gh(output)

    assert is_private_repository("https://github.com/someone/a-repository") is is_private


def test_does_not_take_a_repository_github_cannot_answer_for_as_private(answer_gh):
    answer_gh("true", exit_code=1)

    assert not is_private_repository("https://github.com/someone/a-repository")


def test_does_not_take_a_remote_outside_github_as_private(answer_gh):
    answer_gh("true")

    assert not is_private_repository("../a-local-repository")


def test_reads_the_profile_name(answer_gh):
    answer_gh("Someone Example\n")

    assert read_profile_name() == "Someone Example"


def test_reads_no_profile_name_without_gh(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)

    assert read_profile_name() == ""
