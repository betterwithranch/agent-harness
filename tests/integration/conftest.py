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
def committed_repository(tmp_path):
    repository = tmp_path / "repository"
    identity = ["-c", "user.name=a-name", "-c", "user.email=a-name@example.com"]
    unsigned = ["-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "--quiet", repository], check=True)
    subprocess.run(
        ["git", *identity, *unsigned, "commit", "--quiet", "--allow-empty", "--message=a-commit"],
        cwd=repository,
        check=True,
    )
    return repository


@pytest.fixture
def head_commit(committed_repository):
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=committed_repository,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
