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
def plugin_environ(tmp_path):
    return {"CLAUDE_PLUGIN_DATA": str(tmp_path)}
