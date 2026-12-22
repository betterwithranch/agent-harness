import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import dispatch as dispatch_module
import pytest
from conftest import command, git
from dispatch import SetUp, dispatch, session_from
from repos import Repo

LOG_SETUP = command('echo setup >> "$CLAUDE_PROJECT_DIR/.log"')
LOG_EDIT = command('echo edit >> "$CLAUDE_PROJECT_DIR/.log"')


@pytest.fixture
def set_up(tmp_path):
    return SetUp(tmp_path / "data", "session-1")


def edit(path):
    return {
        "hook_event_name": "PostToolUse",
        "session_id": "session-1",
        "tool_name": "Edit",
        "tool_input": {"file_path": str(path)},
    }


def stop(**fields):
    return {"hook_event_name": "Stop", "session_id": "session-1", **fields}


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
        assert session_from(ENVIRONMENT).root == Path("/work")

    @pytest.mark.parametrize("missing", ["CLAUDE_CODE_REMOTE", "CLAUDE_PROJECT_DIR"])
    def test_runs_nothing_without_each_of_these(self, missing):
        environment = {k: v for k, v in ENVIRONMENT.items() if k != missing}

        assert session_from(environment) is None


class TestDispatch:
    def test_setup_runs_once_before_the_first_edit(self, make_repo, session, set_up):
        hooks = {
            "SessionStart": [{"matcher": "startup|resume", "hooks": [LOG_SETUP]}],
            "PostToolUse": [{"matcher": "Edit|Write", "hooks": [LOG_EDIT]}],
        }
        repo = make_repo("app", hooks)

        dispatch(edit(repo / "a.py"), session, set_up)
        dispatch(edit(repo / "a.py"), session, set_up)

        assert (repo / ".log").read_text().split() == ["setup", "edit", "edit"]

    def test_an_edit_runs_only_the_hooks_of_its_repository(self, make_repo, session, set_up):
        hooks = {"PostToolUse": [{"hooks": [LOG_EDIT]}]}
        first, second = make_repo("first", hooks), make_repo("second", hooks)

        dispatch(edit(first / "a.py"), session, set_up)

        assert (first / ".log").exists()
        assert not (second / ".log").exists()

    def test_stop_runs_only_repositories_with_changes(
        self, make_repo, make_changed_repo, session, set_up
    ):
        hooks = on_stop(command("echo broken >&2; exit 2"))
        make_changed_repo("changed", hooks)
        make_repo("clean", hooks)

        output = dispatch(stop(), session, set_up)

        assert output["decision"] == "block"
        assert "[changed]" in output["reason"]
        assert "broken" in output["reason"]
        assert "[clean]" not in output["reason"]

    def test_combines_an_exit_code_block_with_a_json_block(
        self, make_changed_repo, session, set_up
    ):
        hooks = on_stop(
            command("echo from-stderr >&2; exit 2"),
            command("""echo '{"decision": "block", "reason": "from-json"}'"""),
        )
        make_changed_repo("app", hooks)

        reason = dispatch(stop(), session, set_up)["reason"]

        assert "from-stderr" in reason
        assert "from-json" in reason

    def test_passes_the_payload_on_with_the_repository_as_cwd(
        self, make_changed_repo, session, set_up
    ):
        repo = make_changed_repo("app", on_stop(command("cat > .payload")))

        dispatch(stop(stop_hook_active=True), session, set_up)

        payload = (repo / ".payload").read_text()
        assert '"stop_hook_active": true' in payload
        assert f'"cwd": "{repo}"' in payload

    @pytest.mark.parametrize(
        ("handler", "said"),
        [
            (command("exit 1"), "failed with exit code 1"),
            (command("sleep 5", timeout=0.2), "timed out"),
            (command("true", **{"if": "Edit(*.py)"}), "if is not supported"),
            ({"type": "prompt", "prompt": "x"}, "type prompt is not supported"),
            (command("echo 'No such file' >&2; exit 2"), "failed with exit code 2"),
        ],
    )
    def test_reports_without_blocking(self, make_changed_repo, session, set_up, handler, said):
        make_changed_repo("app", on_stop(handler))

        output = dispatch(stop(), session, set_up)

        assert said in output["systemMessage"]
        assert "decision" not in output

    def test_a_failed_setup_does_not_block(self, make_repo, session, set_up):
        repo = make_repo("app", {"SessionStart": [{"hooks": [command("exit 2")]}]})

        output = dispatch(edit(repo / "a.py"), session, set_up)

        assert "decision" not in output

    def test_failed_setup_runs_again(self, make_repo, session, set_up):
        setup = command('echo setup >> "$CLAUDE_PROJECT_DIR/.log"; exit 1')
        repo = make_repo("app", {"SessionStart": [{"hooks": [setup]}]})

        dispatch(edit(repo / "a.py"), session, set_up)
        dispatch(edit(repo / "a.py"), session, set_up)

        assert (repo / ".log").read_text().split() == ["setup", "setup"]

    def test_setup_output_does_not_keep_a_stop_going(self, make_changed_repo, session, set_up):
        hooks = {"SessionStart": [{"hooks": [command("echo ready")]}]}
        make_changed_repo("app", hooks)

        assert dispatch(stop(), session, set_up) is None

    def test_hooks_out_of_time_are_reported(self, make_changed_repo, session, set_up, monkeypatch):
        monkeypatch.setattr("dispatch.BUDGET_SECONDS", 0)
        make_changed_repo("app", on_stop(command("true")))

        output = dispatch(stop(), session, set_up)

        assert "no time left" in output["systemMessage"]

    def test_a_repository_without_a_default_branch_is_reported(
        self, make_changed_repo, session, set_up
    ):
        repo = make_changed_repo("app", on_stop(command("true")))
        git(repo, "update-ref", "-d", "refs/remotes/origin/main")

        assert "no default branch" in dispatch(stop(), session, set_up)["systemMessage"]

    @pytest.mark.parametrize(
        "handler",
        [
            command("true", timeout="5"),
            {"type": "command"},
            command("true", args="x"),
            command("true\0"),
            "true",
            None,
        ],
    )
    def test_a_malformed_handler_does_not_stop_the_next_one(
        self, make_changed_repo, session, set_up, handler
    ):
        make_changed_repo("app", on_stop(handler, command("exit 2")))

        output = dispatch(stop(), session, set_up)

        assert "[app] Stop hook" in output["systemMessage"]
        assert output["decision"] == "block"

    @pytest.mark.parametrize("field", ["async", "asyncRewake"])
    def test_a_false_async_field_still_runs(self, make_changed_repo, session, set_up, field):
        handler = command("exit 2", **{field: False})
        make_changed_repo("app", on_stop(handler))

        assert dispatch(stop(), session, set_up)["decision"] == "block"

    @pytest.mark.parametrize("background", ["sleep 20 &", "setsid sleep 20 &"])
    def test_a_background_process_does_not_delay_the_result(
        self, make_changed_repo, session, set_up, background
    ):
        handler = command(f"{background} echo ready >&2; exit 2", timeout=5)
        make_changed_repo("app", on_stop(handler))
        started = time.monotonic()

        output = dispatch(stop(), session, set_up)

        assert "ready" in output["reason"]
        assert time.monotonic() - started < 4

    def test_setup_cannot_block(self, make_changed_repo, session, set_up):
        setup = command("""echo '{"decision": "block", "reason": "no"}'""")
        make_changed_repo("app", {"SessionStart": [{"hooks": [setup]}]})

        assert dispatch(stop(), session, set_up) is None

    def test_setup_with_json_and_exit_1_counts_as_done(self, make_repo, session, set_up):
        setup = command("""echo setup >> "$CLAUDE_PROJECT_DIR/.log"; echo '{}'; exit 1""")
        repo = make_repo("app", {"SessionStart": [{"hooks": [setup]}]})

        dispatch(edit(repo / "a.py"), session, set_up)
        dispatch(edit(repo / "a.py"), session, set_up)

        assert (repo / ".log").read_text().split() == ["setup"]

    def test_one_repository_with_bad_settings_does_not_hide_another(
        self, make_changed_repo, session, set_up
    ):
        make_changed_repo("broken", {"Stop": "not a list"})
        make_changed_repo("working", on_stop(command("exit 2")))

        output = dispatch(stop(), session, set_up)

        assert "[broken] Stop hooks did not run" in output["systemMessage"]
        assert "[working]" in output["reason"]


class TestMain:
    def test_terminating_the_dispatcher_kills_the_running_hook(self, make_changed_repo, tmp_path):
        hook = command('echo $$ > "$CLAUDE_PROJECT_DIR/.pid"; exec sleep 30')
        repo = make_changed_repo("app", on_stop(hook))
        environment = os.environ | {
            "CLAUDE_CODE_REMOTE": "true",
            "CLAUDE_PROJECT_DIR": str(repo.parent),
            "CLAUDE_PLUGIN_DATA": str(tmp_path / "data"),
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


def test_only_the_session_start_hooks_that_failed_run_again(make_changed_repo, session, set_up):
    repo = make_changed_repo(
        "app",
        {"SessionStart": [{"hooks": [command("echo >> ok"), command("echo >> bad; exit 1")]}]},
    )

    dispatch(stop(), session, set_up)
    dispatch(stop(), session, set_up)

    assert (repo / "ok").read_text() == "\n"
    assert (repo / "bad").read_text() == "\n\n"


def test_an_unreadable_matcher_leaves_the_other_groups_running(make_repo, session, set_up):
    repo = make_repo(
        "app",
        {
            "PostToolUse": [
                {"matcher": "(?<t>Edit)", "hooks": [command("true")]},
                {"matcher": "Edit", "hooks": [command("touch ran")]},
            ]
        },
    )

    output = dispatch(edit(repo / "file"), session, set_up)

    assert (repo / "ran").exists()
    assert "matcher `(?<t>Edit)` was skipped" in output["systemMessage"]


def test_a_non_object_hook_specific_output_keeps_the_block(make_changed_repo, session, set_up):
    printed = '{"decision":"block","reason":"x","hookSpecificOutput":"oops"}'
    make_changed_repo("app", on_stop(command(f"echo '{printed}'")))

    assert dispatch(stop(), session, set_up)["decision"] == "block"


@pytest.mark.parametrize("event", ["Stop", "PostToolUse"])
def test_a_git_failure_is_reported(make_repo, session, set_up, monkeypatch, event):
    repo = make_repo("app")
    monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", "/dev/null")

    payload = edit(repo / "file") if event == "PostToolUse" else stop()

    output = dispatch(payload, session, set_up)

    assert f"[app] {event} hooks did not run" in output["systemMessage"]
    assert "dubious ownership" in output["systemMessage"]


def test_a_background_process_holding_stdin_does_not_stall_a_large_payload(
    make_repo, session, set_up
):
    hook = command("exec 3<&0; sleep 20 <&3 >/dev/null 2>&1 &", timeout=10)
    repo = make_repo("app", {"PostToolUse": [{"hooks": [hook]}]})
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(repo / "file"), "content": "x" * 1_000_000},
    }

    assert dispatch(payload, session, set_up) is None


def test_malformed_event_settings_are_reported_before_setup_runs(make_repo, session, set_up):
    repo = make_repo(
        "app", {"SessionStart": [{"hooks": [command("touch ran")]}], "PostToolUse": "x"}
    )

    output = dispatch(edit(repo / "file"), session, set_up)

    assert "`hooks.PostToolUse` must be a list" in output["systemMessage"]
    assert not (repo / "ran").exists()


def test_setup_cannot_end_the_turn(make_changed_repo, session, set_up):
    printed = '{"continue":false,"stopReason":"setup says stop"}'
    hooks = on_stop(command("exit 2")) | {
        "SessionStart": [{"hooks": [command(f"echo '{printed}'")]}]
    }
    make_changed_repo("app", hooks)

    output = dispatch(stop(), session, set_up)

    assert output["decision"] == "block"
    assert "continue" not in output


def test_setup_context_from_a_stop_reaches_the_next_edit(make_changed_repo, session, set_up):
    repo = make_changed_repo("app", {"SessionStart": [{"hooks": [command("echo ready")]}]})

    dispatch(stop(), session, set_up)
    first = dispatch(edit(repo / "a.py"), session, set_up)
    second = dispatch(edit(repo / "a.py"), session, set_up)

    assert "ready" in first["hookSpecificOutput"]["additionalContext"]
    assert second is None


def test_one_repository_being_set_up_does_not_block_another(make_repo, set_up):
    first, second = Repo(make_repo("first")), Repo(make_repo("second"))

    with set_up.locked(first), set_up.locked(second):
        pass
