import pytest


@pytest.fixture
def project_directory(tmp_path):
    return tmp_path / "project_directory"


@pytest.fixture
def plugin_environ(tmp_path):
    return {"CLAUDE_PLUGIN_DATA": str(tmp_path)}
