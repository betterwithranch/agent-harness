import io
import subprocess
import sys

import pytest

import check_outgoing_secrets

PUSHED_SHA = "a" * 40
DELETED_REF_SHA = "0" * 40


def compose_ref_lines(*local_shas):
    return "".join(f"refs/heads/a {sha} refs/heads/a {'b' * 40}\n" for sha in local_shas)


def test_passes_a_push_that_only_deletes_refs():
    check = subprocess.run(
        [sys.executable, check_outgoing_secrets.__file__, "origin", "a-url"],
        input=compose_ref_lines(DELETED_REF_SHA),
        text=True,
        check=False,
    )

    assert check.returncode == 0


def test_exits_with_the_result_of_scanning_the_refs_that_are_not_deletions(monkeypatch):
    scanned = []
    monkeypatch.setattr(
        check_outgoing_secrets,
        "scan_outgoing_commits",
        lambda *push: scanned.append(push) or 1,
    )
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(compose_ref_lines(PUSHED_SHA, DELETED_REF_SHA)))

    with pytest.raises(SystemExit) as exit_info:
        check_outgoing_secrets.main()

    assert exit_info.value.code == 1
    assert scanned == [("origin", [PUSHED_SHA])]
