import pytest
from checkout import write_checkout_with_hooks

from hook_discovery import RepositoriesWithSkippedHooks


@pytest.fixture
def session_environ(workspace):
    return {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(workspace)}


def test_finds_the_repositories_inside_the_start_directory(workspace, session_environ):
    app = write_checkout_with_hooks(workspace / "app")
    web = write_checkout_with_hooks(workspace / "web")

    assert RepositoriesWithSkippedHooks.from_environ(
        session_environ
    ) == RepositoriesWithSkippedHooks((app, web))


def test_takes_the_start_repository_in_a_project_thread(workspace, session_environ):
    app = write_checkout_with_hooks(workspace / "app")
    environ = session_environ | {
        "CLAUDE_PROJECT_DIR": str(app),
        "CLAUDE_CODE_PROJECTS_SESSION": "1",
    }

    assert RepositoriesWithSkippedHooks.from_environ(environ) == RepositoriesWithSkippedHooks(
        (app,)
    )


def test_leaves_the_start_repository_to_claude_code_outside_a_project_thread(
    workspace, session_environ
):
    environ = session_environ | {
        "CLAUDE_PROJECT_DIR": str(write_checkout_with_hooks(workspace / "app"))
    }

    assert RepositoriesWithSkippedHooks.from_environ(environ) == RepositoriesWithSkippedHooks()


def test_finds_none_outside_a_cloud_session(workspace, session_environ):
    write_checkout_with_hooks(workspace / "app")
    environ = session_environ | {"CLAUDE_CODE_REMOTE": ""}

    assert RepositoriesWithSkippedHooks.from_environ(environ) == RepositoriesWithSkippedHooks()
