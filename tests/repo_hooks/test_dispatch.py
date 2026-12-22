import os
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import dispatch as dispatch_module
import pytest
from conftest import command, git
from dispatch import dispatch, session_from
from repos import Session

LOG_SETUP = command('echo setup >> "$CLAUDE_PROJECT_DIR/.log"')
LOG_EDIT = command('echo edit >> "$CLAUDE_PROJECT_DIR/.log"')
FAIL = command("echo broken >&2; exit 2")


def edit(path):
    return {
        "hook_event_name": "PostToolUse",
        "session_id": "session-1",
        "tool_name": "Edit",
        "tool_input": {"file_path": str(path)},
    }


def stop():
    return {"hook_event_name": "Stop", "session_id": "session-1"}


@pytest.fixture
def make_changed_repo(make_repo):
    def make(name, hooks=None):
        repo = make_repo(name, hooks)
        (repo / "new.py").write_text("")
        return repo

    return make


def on_stop(*commands):
    return {"Stop": [{"hooks": list(commands)}]}


ENVIRONMENT = {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": "/work"}


class TestSessionFrom:
    def test_starts_at_the_project_directory_in_a_cloud_session(self):
        assert session_from(ENVIRONMENT) == Session(Path("/work"), root_loads_natively=True)

    @pytest.mark.parametrize("missing", ["CLAUDE_CODE_REMOTE", "CLAUDE_PROJECT_DIR"])
    def test_is_not_a_cloud_session_without_each_of_these(self, missing):
        environment = {k: v for k, v in ENVIRONMENT.items() if k != missing}

        assert session_from(environment) is None


class TestDispatch:
    def test_setup_runs_ahead_of_the_edit_hooks(self, make_repo, session):
        hooks = {
            "SessionStart": [{"matcher": "startup|resume", "hooks": [LOG_SETUP]}],
            "PostToolUse": [{"matcher": "Edit|Write", "hooks": [LOG_EDIT]}],
        }
        repo = make_repo("app", hooks)

        dispatch(edit(repo / "a.py"), session)

        assert (repo / ".log").read_text().split() == ["setup", "edit"]

    def test_an_edit_runs_only_the_hooks_of_its_repository(self, make_repo, session):
        hooks = {"PostToolUse": [{"hooks": [LOG_EDIT]}]}
        first, second = make_repo("first", hooks), make_repo("second", hooks)

        dispatch(edit(first / "a.py"), session)

        assert (first / ".log").exists()
        assert not (second / ".log").exists()

    def test_stop_runs_only_repositories_with_changes(self, make_repo, make_changed_repo, session):
        make_changed_repo("changed", on_stop(FAIL))
        make_repo("clean", on_stop(FAIL))

        reason = textwrap.dedent("""\
            [changed] Stop hook `echo broken >&2; exit 2`:
            broken""")
        assert dispatch(stop(), session) == {"decision": "block", "reason": reason}

    def test_only_the_session_start_hooks_that_failed_run_again(self, make_changed_repo, session):
        hooks = [command("echo >> ok"), command("echo >> bad; exit 1")]
        repo = make_changed_repo("app", {"SessionStart": [{"hooks": hooks}]})

        dispatch(stop(), session)
        dispatch(stop(), session)

        assert (repo / "ok").read_text() == "\n"
        assert (repo / "bad").read_text() == "\n\n"

    def test_setup_context_from_a_stop_reaches_the_next_edit(self, make_changed_repo, session):
        repo = make_changed_repo("app", {"SessionStart": [{"hooks": [command("echo ready")]}]})

        at_stop = dispatch(stop(), session)
        first = dispatch(edit(repo / "a.py"), session)
        second = dispatch(edit(repo / "a.py"), session)

        assert at_stop is None
        assert first == {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": "[app] SessionStart hook `echo ready`: ready",
            }
        }
        assert second is None

    @pytest.mark.parametrize(
        ("hooks", "reported"),
        [
            (on_stop(FAIL), True),
            ({"SessionStart": [{"hooks": [FAIL]}]}, True),
            ({"PostToolUse": [{"hooks": [FAIL]}]}, False),
            ({}, False),
        ],
    )
    def test_a_missing_default_branch_is_reported_only_for_hooks_the_event_would_run(
        self, make_repo, session, hooks, reported
    ):
        repo = make_repo("app", hooks)
        git(repo, "update-ref", "-d", "refs/remotes/origin/main")
        report = {
            "systemMessage": "[app] Stop hooks did not run: no default branch found. "
            "Set it with `git remote set-head origin --auto`."
        }

        assert dispatch(stop(), session) == (report if reported else None)

    def test_a_subagents_edit_leaves_setup_context_for_the_main_agent(self, make_repo, session):
        repo = make_repo("app", {"SessionStart": [{"hooks": [command("echo ready")]}]})

        subagent = dispatch(edit(repo / "a.py") | {"agent_id": "agent-1"}, session)
        main = dispatch(edit(repo / "a.py"), session)

        assert subagent is None
        assert main == {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": "[app] SessionStart hook `echo ready`: ready",
            }
        }

    def test_keeps_no_setup_state_without_session_start_hooks(self, make_changed_repo, session):
        repo = make_changed_repo("app", on_stop(command("true")))

        dispatch(stop(), session)

        assert not (repo / ".git" / "agent-harness-set-up").exists()

    def test_unwritable_setup_state_does_not_stop_the_events_hooks(
        self, make_changed_repo, session
    ):
        hooks = on_stop(FAIL) | {"SessionStart": [{"hooks": [command("true")]}]}
        repo = make_changed_repo("app", hooks)
        (repo / ".git" / "agent-harness-set-up").write_text("")

        output = dispatch(stop(), session)

        reason = textwrap.dedent("""\
            [app] Stop hook `echo broken >&2; exit 2`:
            broken""")
        state = repo / ".git" / "agent-harness-set-up"
        assert output == {
            "decision": "block",
            "reason": reason,
            "systemMessage": f"[app] SessionStart setup stopped: [Errno 17] File exists: '{state}'",
        }

    def test_a_failed_save_keeps_what_the_setup_hook_said(self, make_repo, session):
        hook = command(
            'state="$CLAUDE_PROJECT_DIR/.git/agent-harness-set-up"; '
            'rm -r "$state"; touch "$state"; exit 1'
        )
        repo = make_repo("app", {"SessionStart": [{"hooks": [hook]}]})
        state = repo / ".git" / "agent-harness-set-up"

        assert dispatch(edit(repo / "a.py"), session) == {
            "systemMessage": textwrap.dedent(f"""\
                [app] SessionStart hook `{hook["command"]}` failed with exit code 1: 
                [app] SessionStart setup stopped: [Errno 17] File exists: '{state}'""")
        }

    def test_one_repository_with_bad_settings_does_not_hide_another(
        self, make_changed_repo, session
    ):
        make_changed_repo("broken", {"Stop": "not a list"})
        make_changed_repo("working", on_stop(FAIL))
        report = {"systemMessage": "[broken] Stop hooks did not run: `hooks.Stop` must be a list"}

        reason = textwrap.dedent("""\
            [working] Stop hook `echo broken >&2; exit 2`:
            broken""")
        assert dispatch(stop(), session) == {"decision": "block", "reason": reason} | report

    def test_malformed_event_settings_are_reported_without_running_setup(self, make_repo, session):
        hooks = {"SessionStart": [{"hooks": [command("touch ran")]}], "PostToolUse": "x"}
        repo = make_repo("app", hooks)

        output = dispatch(edit(repo / "file"), session)

        assert output == {
            "systemMessage": "[app] PostToolUse hooks did not run: "
            "`hooks.PostToolUse` must be a list"
        }
        assert not (repo / "ran").exists()

    @pytest.mark.parametrize("event", ["Stop", "PostToolUse"])
    def test_a_git_failure_is_reported(self, make_repo, session, tmp_path, monkeypatch, event):
        repo = make_repo("app")
        failing_git = tmp_path / "bin" / "git"
        failing_git.parent.mkdir()
        failing_git.write_text(
            textwrap.dedent("""\
                #!/bin/sh
                echo broken-git >&2
                exit 128
                """)
        )
        failing_git.chmod(0o755)
        monkeypatch.setenv("PATH", str(failing_git.parent), prepend=os.pathsep)
        payload = edit(repo / "file") if event == "PostToolUse" else stop()

        assert dispatch(payload, session) == {
            "systemMessage": f"[app] {event} hooks did not run: broken-git"
        }


class TestMain:
    def test_terminating_the_dispatcher_kills_the_running_hook(self, make_changed_repo):
        hook = command('echo $$ > "$CLAUDE_PROJECT_DIR/.pid"; exec sleep 30')
        repo = make_changed_repo("app", on_stop(hook))
        environment = os.environ | {
            "CLAUDE_CODE_REMOTE": "true",
            "CLAUDE_PROJECT_DIR": str(repo.parent),
        }
        process = subprocess.Popen(
            [sys.executable, dispatch_module.__file__],
            env=environment,
            stdin=subprocess.PIPE,
            text=True,
        )
        process.stdin.write('{"hook_event_name": "Stop", "session_id": "s"}')
        process.stdin.close()
        pid_file = repo / ".pid"
        deadline = time.monotonic() + 10
        while not (pid_file.exists() and pid_file.read_text()) and time.monotonic() < deadline:
            time.sleep(0.05)

        process.send_signal(signal.SIGTERM)
        process.wait(timeout=10)

        with pytest.raises(ProcessLookupError):
            os.kill(int(pid_file.read_text()), 0)
