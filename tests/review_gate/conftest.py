import pytest


@pytest.fixture
def plugin_environ(tmp_path):
    return {"CLAUDE_PLUGIN_DATA": str(tmp_path)}
