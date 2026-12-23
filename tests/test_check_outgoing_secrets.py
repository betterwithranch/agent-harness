import io
import subprocess
import sys

import pytest

import check_outgoing_secrets

DELETED_REF_SHA = "0" * 40
OUTGOING_SHAS = "c" * 40 + "\n"


@pytest.fixture
def commands(monkeypatch):
    ran = []

    def run(command, **options):
        ran.append((command, options.get("input")))
        is_scan = command[0] == "betterleaks"
        return subprocess.CompletedProcess(command, 1 if is_scan else 0, stdout=OUTGOING_SHAS)

    monkeypatch.setattr(subprocess, "run", run)
    return ran


@pytest.fixture
def push(monkeypatch):
    def check(*local_shas):
        ref_lines = "".join(f"refs/heads/a {sha} refs/heads/a {'b' * 40}\n" for sha in local_shas)
        monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
        monkeypatch.setattr(sys, "stdin", io.StringIO(ref_lines))
        check_outgoing_secrets.main()

    return check


def test_scans_the_outgoing_commits_and_exits_with_the_scan_result(commands, push):
    with pytest.raises(SystemExit) as exit_info:
        push("a" * 40, DELETED_REF_SHA)

    assert exit_info.value.code == 1
    assert commands == [
        (["git", "rev-list", "a" * 40, "--not", "--remotes=origin"], None),
        (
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
        ),
    ]


def test_scans_nothing_when_the_push_only_deletes_refs(commands, push):
    push(DELETED_REF_SHA)

    assert commands == []
