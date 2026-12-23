import pytest
from git_repo import GitRepo

from repo_hooks import Repository, SessionRepositories


@pytest.fixture
def session_environ(workspace):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(workspace)}


def test_finds_the_repositories_inside_the_start_directory(workspace, repo, session_environ):
    other = GitRepo(workspace / "other")

    assert SessionRepositories.from_environ(session_environ) == SessionRepositories(
        (Repository(repo.path), Repository(other.path))
    )


def test_takes_the_start_repository_in_a_project_thread(repo, session_environ):
    environ = session_environ | {
        "CLAUDE_PROJECT_DIR": str(repo.path),
        "CLAUDE_CODE_PROJECTS_SESSION": "1",
    }

    assert SessionRepositories.from_environ(environ) == SessionRepositories(
        (Repository(repo.path),)
    )


def test_leaves_the_start_repository_to_claude_code_outside_a_project_thread(repo, session_environ):
    environ = session_environ | {"CLAUDE_PROJECT_DIR": str(repo.path)}

    assert SessionRepositories.from_environ(environ) == SessionRepositories()


def test_finds_none_outside_a_cloud_session(repo, session_environ):
    environ = session_environ | {"CLAUDE_CODE_REMOTE": ""}

    assert SessionRepositories.from_environ(environ) == SessionRepositories()
