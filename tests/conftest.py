import pytest


@pytest.fixture
def start_directory(tmp_path):
    return tmp_path / "start_directory"
