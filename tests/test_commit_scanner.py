import subprocess
from functools import partial
from unittest.mock import Mock

import pytest

from commit_scanner import find_secrets, find_values

COMMITS = ["a" * 40, "b" * 40]
VALUES = {"a-name": "a value", "another-name": "another.value"}
SCAN_EXIT_CODE = 2
BOTH_SEARCHES = [find_secrets, partial(find_values, values=VALUES)]


@pytest.fixture
def run_betterleaks(monkeypatch):
    run = Mock(return_value=subprocess.CompletedProcess("betterleaks", SCAN_EXIT_CODE))
    monkeypatch.setattr(subprocess, "run", run)
    return run


@pytest.mark.parametrize("find", BOTH_SEARCHES)
def test_scans_the_given_commits(run_betterleaks, find):
    find(COMMITS)

    assert run_betterleaks.call_args.args[0] == [
        "betterleaks",
        "git",
        ".",
        "--commit-list-file=-",
        "--include=merges,commit-messages",
        "--allow-external-objects",
        "--redact",
    ]
    assert run_betterleaks.call_args.kwargs["input"] == f"{'a' * 40}\n{'b' * 40}\n"


def test_searches_for_secrets_with_the_default_rules(run_betterleaks):
    find_secrets(COMMITS)

    assert run_betterleaks.call_args.kwargs["env"] is None


def test_searches_for_values_with_a_content_rule_and_a_file_name_rule_for_each(run_betterleaks):
    find_values(COMMITS, VALUES)

    rules = run_betterleaks.call_args.kwargs["env"]["BETTERLEAKS_CONFIG_TOML"]
    assert rules.split("\n") == [
        "[[rules]]",
        'id = "a-name"',
        r"regex = '''(?i)\Qa value\E'''",
        "[[rules]]",
        'id = "a-name-in-file-name"',
        r"path = '''(?i)\Qa value\E'''",
        "[[rules]]",
        'id = "another-name"',
        r"regex = '''(?i)\Qanother.value\E'''",
        "[[rules]]",
        'id = "another-name-in-file-name"',
        r"path = '''(?i)\Qanother.value\E'''",
        "",
    ]


@pytest.mark.parametrize("find", BOTH_SEARCHES)
def test_returns_the_exit_code_of_the_scan(run_betterleaks, find):
    assert find(COMMITS) == SCAN_EXIT_CODE


@pytest.mark.parametrize("find", BOTH_SEARCHES)
def test_runs_nothing_without_commits(run_betterleaks, find):
    assert find([]) == 0
    run_betterleaks.assert_not_called()


def test_runs_nothing_without_values(run_betterleaks):
    assert find_values(COMMITS, {}) == 0
    run_betterleaks.assert_not_called()


@pytest.mark.parametrize("find", BOTH_SEARCHES)
def test_fails_with_the_install_command_when_betterleaks_is_missing(run_betterleaks, capsys, find):
    run_betterleaks.side_effect = FileNotFoundError("betterleaks")

    assert find(COMMITS) == 1
    assert "pip install betterleaks-cli" in capsys.readouterr().err
