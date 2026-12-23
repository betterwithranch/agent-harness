import pytest


@pytest.fixture
def project_directory(tmp_path):
    return tmp_path / "project_directory"
