import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from skill_run_tracking import RunCountTracker


@pytest.fixture(autouse=True)
def isolated_environ(monkeypatch):
    for name in list(os.environ):
        if name.startswith("CLAUDE_"):
            monkeypatch.delenv(name)


@pytest.fixture
def project_directory(tmp_path):
    return tmp_path / "project_directory"


@pytest.fixture
def plugin_data_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
    return tmp_path


@pytest.fixture
def session_id():
    return "a-session"


@pytest.fixture
def run_count_tracker(plugin_data_directory, session_id):
    return RunCountTracker.for_session(os.environ, session_id)


@pytest.fixture
def create_repository():
    def create(directory: Path, **commands: str) -> Path:
        hooks = {
            event: [{"hooks": [{"type": "command", "command": command}]}]
            for event, command in commands.items()
        }
        (directory / ".git").mkdir(parents=True)
        (directory / ".claude").mkdir()
        (directory / ".claude" / "settings.json").write_text(json.dumps({"hooks": hooks}))
        return directory

    return create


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
