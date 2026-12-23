import subprocess
from unittest.mock import Mock

import pytest

from outgoing_commit_scanning import scan_outgoing_commits

PUSHED_SHA = "a" * 40
OUTGOING_SHAS = "c" * 40 + "\n"
SCAN_EXIT_CODE = 2


def compose_completed_process(exit_code):
    return subprocess.CompletedProcess("a-command", exit_code, stdout=OUTGOING_SHAS)


@pytest.fixture
def run_command(monkeypatch):
    run = Mock(return_value=compose_completed_process(SCAN_EXIT_CODE))
    monkeypatch.setattr(subprocess, "run", run)
    return run


def test_selects_the_pushed_commits_missing_from_the_remote(run_command):
    scan_outgoing_commits("origin", [PUSHED_SHA])

    assert run_command.call_args_list[0].args[0] == [
        "git",
        "rev-list",
        PUSHED_SHA,
        "--not",
        "--remotes=origin",
    ]


def test_scans_the_selected_commits_for_secrets(run_command):
    scan_outgoing_commits("origin", [PUSHED_SHA])

    scan_call = run_command.call_args_list[1]
    assert scan_call.args[0] == [
        "betterleaks",
        "git",
        ".",
        "--commit-list-file=-",
        "--include=merges,commit-messages",
        "--allow-external-objects",
        "--redact",
    ]
    assert scan_call.kwargs["input"] == OUTGOING_SHAS


def test_scans_with_the_rules_it_is_given(run_command):
    scan_outgoing_commits("origin", [PUSHED_SHA], "some rules")

    assert run_command.call_args.kwargs["env"]["BETTERLEAKS_CONFIG_TOML"] == "some rules"


def test_leaves_the_environment_alone_without_rules(run_command):
    scan_outgoing_commits("origin", [PUSHED_SHA])

    assert run_command.call_args.kwargs["env"] is None


def test_returns_the_exit_code_of_the_scan(run_command):
    assert scan_outgoing_commits("origin", [PUSHED_SHA]) == SCAN_EXIT_CODE


def test_runs_no_command_when_nothing_is_pushed(run_command):
    assert scan_outgoing_commits("origin", []) == 0
    run_command.assert_not_called()


def test_fails_with_the_install_command_when_betterleaks_is_missing(run_command, capsys):
    run_command.side_effect = [compose_completed_process(0), FileNotFoundError("betterleaks")]

    assert scan_outgoing_commits("origin", [PUSHED_SHA]) == 1
    assert "pip install betterleaks-cli" in capsys.readouterr().err
