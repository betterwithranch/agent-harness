from pathlib import Path

import pytest
from conftest import command, git
from dispatch import SetUp, dispatch, handle, session_root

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


def on_stop(*commands):
    return {"Stop": [{"hooks": list(commands)}]}


ENVIRONMENT = {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": "/work"}


class TestSessionRoot:
    def test_is_the_project_directory_in_a_cloud_session(self):
        assert session_root(ENVIRONMENT) == Path("/work")

    @pytest.mark.parametrize("missing", ["CLAUDE_CODE_REMOTE", "CLAUDE_PROJECT_DIR"])
    def test_runs_nothing_without_each_of_these(self, missing):
        environment = {k: v for k, v in ENVIRONMENT.items() if k != missing}

        assert session_root(environment) is None


class TestHandle:
    @pytest.fixture
    def send(self, workspace, tmp_path):
        def send(event, **fields):
            payload = {"hook_event_name": event, "session_id": "session-1", **fields}
            return handle(payload, workspace, {}, tmp_path / "data")

        return send

    @pytest.fixture
    def blocking(self, make_repo):
        def make(name):
            path = make_repo(name, on_stop(command("exit 2")))
            (path / "new.py").write_text("")
            return path

        return make

    def test_a_repository_present_at_the_start_runs_its_hooks(self, send, blocking):
        blocking("app")

        send("SessionStart")

        assert "[app]" in send("Stop")["reason"]

    def test_a_repository_cloned_later_runs_nothing(self, send, blocking):
        send("SessionStart")
        blocking("cloned")

        assert send("Stop") is None

    def test_a_resume_does_not_adopt_a_later_clone(self, send, blocking):
        send("SessionStart")
        blocking("cloned")

        send("SessionStart")

        assert send("Stop") is None

    @pytest.fixture
    def attach(self, send):
        def attach(**tool_input):
            tool = "mcp__claude-code-remote__register_repo_root"
            return send("PostToolUse", tool_name=tool, tool_input=tool_input)

        return attach

    @pytest.mark.parametrize("given_directory", [True, False])
    def test_a_registered_repository_runs_its_hooks(self, send, blocking, attach, given_directory):
        send("SessionStart")
        path = blocking("added")
        directory = {"directory": str(path)} if given_directory else {}

        attach(owner="Acme", repo="added", **directory)

        assert "[added]" in send("Stop")["reason"]

    def test_registering_another_repository_name_adds_nothing(self, send, blocking, attach):
        send("SessionStart")
        path = blocking("cloned")

        attach(owner="acme", repo="other", directory=str(path))

        assert send("Stop") is None

    def test_registering_without_a_start_record_keeps_the_warning(self, send, blocking, attach):
        blocking("app")

        attach(owner="acme", repo="app")

        assert "weren't recorded" in send("Stop")["systemMessage"]

    def test_the_record_outlives_a_new_session_id(self, workspace, tmp_path, blocking):
        blocking("app")
        environment = {"CLAUDE_CODE_REMOTE_SESSION_ID": "cse_1"}
        start = {"hook_event_name": "SessionStart", "session_id": "before-clear"}
        handle(start, workspace, environment, tmp_path / "data")

        stop_after = {"hook_event_name": "Stop", "session_id": "after-clear"}
        output = handle(stop_after, workspace, environment, tmp_path / "data")

        assert "[app]" in output["reason"]

    def test_without_a_record_it_says_hooks_did_not_run(self, send, blocking):
        blocking("app")

        assert "weren't recorded" in send("Stop")["systemMessage"]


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

    def test_stop_runs_only_repositories_with_changes(self, make_repo, session, set_up):
        hooks = on_stop(command("echo broken >&2; exit 2"))
        changed = make_repo("changed", hooks)
        make_repo("clean", hooks)
        (changed / "new.py").write_text("")

        output = dispatch(stop(), session, set_up)

        assert output["decision"] == "block"
        assert "[changed]" in output["reason"]
        assert "broken" in output["reason"]
        assert "[clean]" not in output["reason"]

    def test_combines_an_exit_code_block_with_a_json_block(self, make_repo, session, set_up):
        hooks = on_stop(
            command("echo from-stderr >&2; exit 2"),
            command("""echo '{"decision": "block", "reason": "from-json"}'"""),
        )
        (make_repo("app", hooks) / "new.py").write_text("")

        reason = dispatch(stop(), session, set_up)["reason"]

        assert "from-stderr" in reason
        assert "from-json" in reason

    def test_passes_the_payload_on_with_the_repository_as_cwd(self, make_repo, session, set_up):
        repo = make_repo("app", on_stop(command("cat > .payload")))
        (repo / "new.py").write_text("")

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
    def test_reports_without_blocking(self, make_repo, session, set_up, handler, said):
        (make_repo("app", on_stop(handler)) / "new.py").write_text("")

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

    def test_setup_output_does_not_keep_a_stop_going(self, make_repo, session, set_up):
        hooks = {"SessionStart": [{"hooks": [command("echo ready")]}]}
        (make_repo("app", hooks) / "new.py").write_text("")

        assert dispatch(stop(), session, set_up) is None

    def test_hooks_out_of_time_are_reported(self, make_repo, session, set_up, monkeypatch):
        monkeypatch.setattr("dispatch.BUDGET_SECONDS", 0)
        (make_repo("app", on_stop(command("true"))) / "new.py").write_text("")

        output = dispatch(stop(), session, set_up)

        assert "no time left" in output["systemMessage"]

    def test_a_repository_without_a_default_branch_is_reported(self, make_repo, session, set_up):
        repo = make_repo("app", on_stop(command("true")))
        git(repo, "update-ref", "-d", "refs/remotes/origin/main")
        (repo / "new.py").write_text("")

        assert "no default branch" in dispatch(stop(), session, set_up)["systemMessage"]

    def test_one_repository_with_bad_settings_does_not_hide_another(
        self, make_repo, session, set_up
    ):
        broken = make_repo("broken", {"Stop": "not a list"})
        (broken / "new.py").write_text("")
        (make_repo("working", on_stop(command("exit 2"))) / "new.py").write_text("")

        output = dispatch(stop(), session, set_up)

        assert "[broken] Stop hooks did not run" in output["systemMessage"]
        assert "[working]" in output["reason"]
