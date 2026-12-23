import os

import pytest
from git_repo import GitRepo
from repository import Repository
from run_repo_hooks import session_repositories
from stop_process import StopProcess


@pytest.fixture
def environ(workspace):
    return os.environ | {
        "CLAUDE_CODE_REMOTE": "true",
        "CLAUDE_PROJECT_DIR": str(workspace),
        "CLAUDE_CODE_PROJECTS_SESSION": "",
    }


@pytest.fixture
def stop_process(environ):
    return StopProcess(environ)


class TestSessionRepositories:
    def test_finds_the_repositories_inside_the_start_directory(self, workspace, repo, environ):
        other = GitRepo(workspace / "other")

        assert session_repositories(environ) == [Repository(repo.path), Repository(other.path)]

    @pytest.mark.parametrize(("project_thread", "found"), [("", 0), ("1", 1)])
    def test_takes_the_start_repository_only_in_a_project_thread(
        self, repo, environ, project_thread, found
    ):
        environ |= {
            "CLAUDE_PROJECT_DIR": str(repo.path),
            "CLAUDE_CODE_PROJECTS_SESSION": project_thread,
        }

        assert session_repositories(environ) == [Repository(repo.path)] * found

    def test_finds_none_outside_a_cloud_session(self, repo, environ):
        environ["CLAUDE_CODE_REMOTE"] = ""

        assert session_repositories(environ) == []


class TestStop:
    def test_blocks_on_a_failing_check_in_a_changed_repository(self, repo, stop_process):
        repo.commit_hooks(Stop="echo lint failed >&2; exit 2")
        repo.write("new.py", "")

        assert stop_process.run() == {
            "decision": "block",
            "reason": f"[{repo.path}] Stop hook `echo lint failed >&2; exit 2`:\nlint failed",
        }

    def test_runs_nothing_in_an_unchanged_repository(self, repo, stop_process):
        repo.commit_hooks(Stop="exit 2")

        assert stop_process.run() == {}

    def test_runs_session_start_hooks_once_before_the_stop_hooks(self, repo, stop_process):
        repo.commit_hooks(SessionStart="echo start >> log", Stop="echo stop >> log")
        repo.write("new.py", "")

        stop_process.run()
        stop_process.run()

        assert (repo.path / "log").read_text() == "start\nstop\nstop\n"

    def test_reports_a_failed_session_start_hook_and_runs_it_again(self, repo, stop_process):
        repo.commit_hooks(SessionStart="echo no uv >&2; exit 2", Stop="true")
        repo.write("new.py", "")
        message = f"[{repo.path}] SessionStart hook `echo no uv >&2; exit 2`:\nno uv"

        assert [stop_process.run(), stop_process.run()] == [{"systemMessage": message}] * 2

    def test_broken_settings_in_one_repository_do_not_hide_another(
        self, workspace, repo, stop_process
    ):
        repo.commit_settings({"hooks": {"Stop": [{}]}})
        repo.write("new.py", "")
        other = GitRepo(workspace / "other")
        other.commit_hooks(Stop="exit 2")
        other.write("new.py", "")

        assert stop_process.run() == {
            "decision": "block",
            "reason": f"[{other.path}] Stop hook `exit 2`:\n",
            "systemMessage": f"[{repo.path}] hooks did not run: 'hooks'",
        }

    def test_an_invalid_matcher_in_one_repository_does_not_stop_the_hook(self, repo, stop_process):
        group = {"matcher": "*startup", "hooks": []}
        repo.commit_settings(
            {"hooks": {"SessionStart": [group], "Stop": [{"hooks": [{"type": "command"}]}]}}
        )
        repo.write("new.py", "")

        assert stop_process.run() == {
            "systemMessage": f"[{repo.path}] hooks did not run: nothing to repeat at position 0"
        }
