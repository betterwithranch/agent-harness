import pytest
from changes import git


def commit(repo):
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "change")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A branch of a repository, level with origin/main and with nothing changed."""
    for name, value in (("NAME", "Test"), ("EMAIL", "test@example.com")):
        monkeypatch.setenv(f"GIT_AUTHOR_{name}", value)
        monkeypatch.setenv(f"GIT_COMMITTER_{name}", value)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    path = tmp_path / "my repo"
    path.mkdir()
    git(path, "init", "-b", "main")
    (path / "app.py").write_text("one\n")
    commit(path)
    git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(path, "checkout", "-b", "work")
    return path
