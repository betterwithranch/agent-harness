import subprocess
from functools import partial
from unittest.mock import Mock

import pytest

from commit_scanner import find_secrets, find_values
from commit_scanner.search_rules import format_search_rules

COMMITS = ["a" * 40, "b" * 40]
VALUES = {"a-name": "a value", "another-name": "another.value"}
SCAN_EXIT_CODE = 2
BOTH_SEARCHES = [find_secrets, partial(find_values, values=VALUES)]


@pytest.fixture
def run_betterleaks(monkeypatch):
    run = Mock(return_value=subprocess.CompletedProcess("betterleaks", SCAN_EXIT_CODE))
    monkeypatch.setattr(subprocess, "run", run)
    return run


def test_runs_betterleaks_over_a_commit_list(run_betterleaks):
    find_secrets(COMMITS)

    assert run_betterleaks.call_args.args[0] == [
        "betterleaks",
        "git",
        ".",
        "--commit-list-file=-",
        "--include=merges,commit-messages",
        "--allow-external-objects",
        "--redact",
    ]


@pytest.mark.parametrize("find", BOTH_SEARCHES)
def test_lists_the_given_commits_for_betterleaks(run_betterleaks, find):
    find(COMMITS)

    assert run_betterleaks.call_args.kwargs["input"] == f"{'a' * 40}\n{'b' * 40}\n"


def test_searches_for_secrets_with_the_default_rules(run_betterleaks):
    find_secrets(COMMITS)

    assert run_betterleaks.call_args.kwargs["env"] is None


def test_searches_for_values_with_the_rules_formatted_for_them(run_betterleaks):
    find_values(COMMITS, VALUES)

    environment = run_betterleaks.call_args.kwargs["env"]
    assert environment["BETTERLEAKS_CONFIG_TOML"] == format_search_rules(VALUES)


@pytest.mark.parametrize("find", BOTH_SEARCHES)
def test_returns_the_exit_code_of_the_scan(run_betterleaks, find):
    assert find(COMMITS) == SCAN_EXIT_CODE


def test_passes_without_commits(run_betterleaks):
    assert find_secrets([]) == 0


def test_passes_without_values(run_betterleaks):
    assert find_values(COMMITS, {}) == 0


def test_fails_when_betterleaks_is_missing(run_betterleaks):
    run_betterleaks.side_effect = FileNotFoundError("betterleaks")

    assert find_secrets(COMMITS) == 1


def test_prints_the_install_command_when_betterleaks_is_missing(run_betterleaks, capsys):
    run_betterleaks.side_effect = FileNotFoundError("betterleaks")

    find_secrets(COMMITS)

    assert "pip install betterleaks-cli" in capsys.readouterr().err
