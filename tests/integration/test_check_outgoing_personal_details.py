import io
import sys

import pytest

import check_outgoing_personal_details

PUSHED_SHA = "a" * 40
ACCOUNT_EMAIL = "someone@example.invalid"


def test_exits_with_the_result_of_scanning_what_git_and_claude_code_pass(monkeypatch):
    scanned = []
    monkeypatch.setattr(
        check_outgoing_personal_details,
        "scan_for_personal_details",
        lambda *push: scanned.append(push) or 1,
    )
    monkeypatch.setenv("CLAUDE_CODE_USER_EMAIL", ACCOUNT_EMAIL)
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    ref_line = f"refs/heads/a {PUSHED_SHA} refs/heads/a {'b' * 40}\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(ref_line))

    with pytest.raises(SystemExit) as exit_info:
        check_outgoing_personal_details.main()

    assert exit_info.value.code == 1
    assert scanned == [("origin", "a-url", [PUSHED_SHA], ACCOUNT_EMAIL)]
