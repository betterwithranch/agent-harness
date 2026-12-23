import os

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
