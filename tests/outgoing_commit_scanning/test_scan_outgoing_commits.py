import subprocess

import pytest

from outgoing_commit_scanning import scan_outgoing_commits

PUSHED_SHA = "a" * 40
OUTGOING_SHAS = "c" * 40 + "\n"
SCAN_EXIT_CODE = 2


@pytest.fixture
def commands(monkeypatch):
    ran = []

    def run(command, **options):
        ran.append((command, options.get("input")))
        return subprocess.CompletedProcess(command, SCAN_EXIT_CODE, stdout=OUTGOING_SHAS)

    monkeypatch.setattr(subprocess, "run", run)
    return ran


@pytest.fixture
def betterleaks_missing(monkeypatch):
    def run(command, **options):
        if command[0] == "betterleaks":
            raise FileNotFoundError(command[0])
        return subprocess.CompletedProcess(command, 0, stdout=OUTGOING_SHAS)

    monkeypatch.setattr(subprocess, "run", run)


def test_selects_the_pushed_commits_missing_from_the_remote(commands):
    scan_outgoing_commits("origin", [PUSHED_SHA])

    selection_command, _ = commands[0]
    assert selection_command == ["git", "rev-list", PUSHED_SHA, "--not", "--remotes=origin"]


def test_scans_the_selected_commits_for_secrets(commands):
    scan_outgoing_commits("origin", [PUSHED_SHA])

    assert commands[1] == (
        [
            "betterleaks",
            "git",
            ".",
            "--commit-list-file=-",
            "--include=merges,commit-messages",
            "--allow-external-objects",
            "--redact",
        ],
        OUTGOING_SHAS,
    )


@pytest.fixture
def scan_environments(monkeypatch):
    environments = []

    def run(command, **options):
        environments.append(options.get("env"))
        return subprocess.CompletedProcess(command, 0, stdout=OUTGOING_SHAS)

    monkeypatch.setattr(subprocess, "run", run)
    return environments


def test_scans_with_the_rules_it_is_given(scan_environments):
    scan_outgoing_commits("origin", [PUSHED_SHA], "some rules")

    assert scan_environments[1]["BETTERLEAKS_CONFIG_TOML"] == "some rules"


def test_leaves_the_environment_alone_without_rules(scan_environments):
    scan_outgoing_commits("origin", [PUSHED_SHA])

    assert scan_environments[1] is None


def test_returns_the_exit_code_of_the_scan(commands):
    assert scan_outgoing_commits("origin", [PUSHED_SHA]) == SCAN_EXIT_CODE


def test_runs_no_command_when_nothing_is_pushed(commands):
    assert scan_outgoing_commits("origin", []) == 0
    assert commands == []


def test_fails_with_the_install_command_when_betterleaks_is_missing(betterleaks_missing, capsys):
    assert scan_outgoing_commits("origin", [PUSHED_SHA]) == 1
    assert "pip install betterleaks-cli" in capsys.readouterr().err
