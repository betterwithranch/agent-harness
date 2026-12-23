from pathlib import Path

import pytest

from hooks.claude.claude_code_session import ClaudeCodeSession


def test_from_environ_reads_where_and_how_the_session_started():
    environ = {
        "CLAUDE_PROJECT_DIR": "/home/user",
        "CLAUDE_CODE_REMOTE": "true",
        "CLAUDE_CODE_PROJECTS_SESSION": "1",
    }

    assert ClaudeCodeSession.from_environ(environ) == ClaudeCodeSession(
        Path("/home/user"), is_cloud=True, is_project_thread=True
    )


@pytest.mark.parametrize(
    ("repository", "is_project_thread", "loaded"),
    [("/work/app", False, True), ("/work/app", True, False), ("/work/app/web", False, False)],
)
def test_claude_code_loads_only_the_start_repositorys_hooks_outside_a_project_thread(
    repository, is_project_thread, loaded
):
    session = ClaudeCodeSession(Path("/work/app"), True, is_project_thread)

    assert session.loads_hooks_of(Path(repository)) is loaded
