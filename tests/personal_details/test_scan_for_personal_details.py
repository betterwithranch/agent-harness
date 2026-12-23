import importlib

import pytest

from personal_details import scan_for_personal_details

MODULE = importlib.import_module("personal_details.scan_for_personal_details")
REMOTE_URL = "a-remote-url"
PUSHED_SHAS = ["a" * 40]
ACCOUNT_EMAIL = "someone@example.invalid"
SCAN_EXIT_CODE = 2


@pytest.fixture
def scans(monkeypatch):
    ran = []
    monkeypatch.setattr(
        MODULE, "scan_outgoing_commits", lambda *scan: ran.append(scan) or SCAN_EXIT_CODE
    )
    return ran


@pytest.fixture(autouse=True)
def public_repository(monkeypatch):
    monkeypatch.setattr(MODULE, "is_private_repository", lambda url: False)


@pytest.fixture(autouse=True)
def profile_name(monkeypatch):
    monkeypatch.setattr(MODULE, "read_profile_name", lambda: "Someone Example")


def scan(account_email=ACCOUNT_EMAIL):
    return scan_for_personal_details("origin", REMOTE_URL, PUSHED_SHAS, account_email)


def test_scans_nothing_for_a_private_repository(scans, monkeypatch):
    monkeypatch.setattr(MODULE, "is_private_repository", lambda url: True)

    assert scan() == 0
    assert scans == []


def test_returns_the_exit_code_of_the_scan(scans):
    assert scan() == SCAN_EXIT_CODE


def test_scans_with_a_content_rule_and_a_file_name_rule_for_each_value(scans):
    scan()

    ((_, _, rules),) = scans
    assert rules.split("\n") == [
        "[[rules]]",
        'id = "account-email"',
        r"regex = '''(?i)\Qsomeone@example.invalid\E'''",
        "[[rules]]",
        'id = "account-email-in-file-name"',
        r"path = '''(?i)\Qsomeone@example.invalid\E'''",
        "[[rules]]",
        'id = "full-name"',
        r"regex = '''(?i)\QSomeone Example\E'''",
        "[[rules]]",
        'id = "full-name-in-file-name"',
        r"path = '''(?i)\QSomeone Example\E'''",
        "",
    ]


def test_leaves_out_a_value_that_is_unknown(scans):
    scan(account_email="")

    ((_, _, rules),) = scans
    assert "account-email" not in rules


def test_scans_nothing_when_no_value_is_known(scans, monkeypatch):
    monkeypatch.setattr(MODULE, "read_profile_name", lambda: "")

    assert scan(account_email="") == 0
    assert scans == []
