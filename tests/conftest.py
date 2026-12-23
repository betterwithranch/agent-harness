import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def module_command():
    def command(module):
        return [sys.executable, str(PLUGIN_ROOT), module.__name__]

    return command


@pytest.fixture
def create_fake_git(tmp_path):
    def create(version_output):
        directory = tmp_path / "bin"
        directory.mkdir()
        executable = directory / "git"
        executable.write_text(f"#!/bin/sh\necho '{version_output}'\n")
        executable.chmod(0o755)
        return directory

    return create


@pytest.fixture
def plugin_environ(tmp_path):
    return {"CLAUDE_PLUGIN_DATA": str(tmp_path)}
