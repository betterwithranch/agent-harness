import subprocess
from unittest.mock import Mock

import pytest

from commit_scanner import CommitScanner
from commit_scanner.search_rules import format_search_rules

COMMITS = ["a" * 40, "b" * 40]
VALUES = {"a-name": "a value"}
SCAN_EXIT_CODE = 2


@pytest.fixture
def run_betterleaks(monkeypatch):
    run = Mock(return_value=subprocess.CompletedProcess("betterleaks", SCAN_EXIT_CODE))
    monkeypatch.setattr(subprocess, "run", run)
    return run


@pytest.fixture
def scanner():
    return CommitScanner.for_secrets()


def test_runs_betterleaks_over_a_commit_list(run_betterleaks, scanner):
    scanner.scan(COMMITS)

    assert run_betterleaks.call_args.args[0] == [
        "betterleaks",
        "git",
        ".",
        "--commit-list-file=-",
        "--include=merges,commit-messages",
        "--allow-external-objects",
        "--redact",
    ]


def test_lists_the_given_commits_for_betterleaks(run_betterleaks, scanner):
    scanner.scan(COMMITS)

    assert run_betterleaks.call_args.kwargs["input"] == f"{'a' * 40}\n{'b' * 40}\n"


def test_returns_the_exit_code_of_the_scan(run_betterleaks, scanner):
    assert scanner.scan(COMMITS) == SCAN_EXIT_CODE


def test_passes_without_commits(run_betterleaks, scanner):
    assert scanner.scan([]) == 0


def test_fails_when_betterleaks_is_missing(run_betterleaks, scanner):
    run_betterleaks.side_effect = FileNotFoundError("betterleaks")

    assert scanner.scan(COMMITS) == 1


def test_prints_the_install_command_when_betterleaks_is_missing(run_betterleaks, scanner, capsys):
    run_betterleaks.side_effect = FileNotFoundError("betterleaks")

    scanner.scan(COMMITS)

    assert "pip install betterleaks-cli" in capsys.readouterr().err


def test_scans_for_secrets_with_the_default_rules(run_betterleaks):
    CommitScanner.for_secrets().scan(COMMITS)

    assert run_betterleaks.call_args.kwargs["env"] is None


def test_scans_for_values_with_the_rules_formatted_for_them(run_betterleaks):
    CommitScanner.for_values(VALUES).scan(COMMITS)

    environment = run_betterleaks.call_args.kwargs["env"]
    assert environment["BETTERLEAKS_CONFIG_TOML"] == format_search_rules(VALUES)


def test_passes_without_values(run_betterleaks):
    assert CommitScanner.for_values({}).scan(COMMITS) == 0
