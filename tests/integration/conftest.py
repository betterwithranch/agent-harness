import json
import subprocess
import sys
from types import ModuleType

import pytest


@pytest.fixture
def run_hook_script():
    def run(module: ModuleType, payload: dict[str, object]) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            [sys.executable, module.__file__],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=False,
        )

    return run


@pytest.fixture
def run_git_in_repository(tmp_path):
    settings = [
        "-c",
        "user.name=a-name",
        "-c",
        "user.email=a-name@example.com",
        "-c",
        "commit.gpgsign=false",
    ]

    def run(*arguments: str) -> str:
        return subprocess.run(
            ["git", *settings, *arguments],
            cwd=tmp_path / "repository",
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    return run


@pytest.fixture
def committed_repository(tmp_path, run_git_in_repository):
    repository = tmp_path / "repository"
    subprocess.run(["git", "init", "--quiet", repository], check=True)
    run_git_in_repository("commit", "--quiet", "--allow-empty", "--message=a-commit")
    return repository


@pytest.fixture
def head_commit(committed_repository, run_git_in_repository):
    return run_git_in_repository("rev-parse", "HEAD")


@pytest.fixture
def head_tree(committed_repository, run_git_in_repository):
    return run_git_in_repository("rev-parse", "HEAD^{tree}")
