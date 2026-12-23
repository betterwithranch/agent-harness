import pytest
from git_repo import GitRepo


@pytest.fixture
def workspace(tmp_path):
    return tmp_path / "workspace"


@pytest.fixture
def repo(workspace):
    return GitRepo(workspace / "app")
