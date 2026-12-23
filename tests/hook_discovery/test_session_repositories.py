import pytest
from checkout import write_checkout

from hook_discovery import SessionRepositories


@pytest.fixture
def session_environ(workspace):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(workspace)}


def test_finds_the_repositories_inside_the_start_directory(workspace, session_environ):
    app = write_checkout(workspace / "app")
    web = write_checkout(workspace / "web")

    assert SessionRepositories.from_environ(session_environ) == SessionRepositories((app, web))


def test_takes_the_start_repository_in_a_project_thread(workspace, session_environ):
    app = write_checkout(workspace / "app")
    environ = session_environ | {
        "CLAUDE_PROJECT_DIR": str(app),
        "CLAUDE_CODE_PROJECTS_SESSION": "1",
    }

    assert SessionRepositories.from_environ(environ) == SessionRepositories((app,))


def test_leaves_the_start_repository_to_claude_code_outside_a_project_thread(
    workspace, session_environ
):
    environ = session_environ | {"CLAUDE_PROJECT_DIR": str(write_checkout(workspace / "app"))}

    assert SessionRepositories.from_environ(environ) == SessionRepositories()


def test_finds_none_outside_a_cloud_session(workspace, session_environ):
    write_checkout(workspace / "app")
    environ = session_environ | {"CLAUDE_CODE_REMOTE": ""}

    assert SessionRepositories.from_environ(environ) == SessionRepositories()
