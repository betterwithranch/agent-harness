from unittest.mock import ANY, Mock

import pytest

import scan_for_personal_details

REMOTE_URL = "a-remote-url"
PUSHED_SHAS = ["a" * 40]
ACCOUNT_EMAIL = "someone@example.invalid"
SCAN_EXIT_CODE = 2


@pytest.fixture
def scan_commits(monkeypatch):
    mock = Mock(return_value=SCAN_EXIT_CODE)
    monkeypatch.setattr(scan_for_personal_details, "scan_outgoing_commits", mock)
    return mock


@pytest.fixture(autouse=True)
def public_repository(monkeypatch):
    monkeypatch.setattr(
        scan_for_personal_details, "is_private_repository", Mock(return_value=False)
    )


@pytest.fixture(autouse=True)
def profile_name(monkeypatch):
    monkeypatch.setattr(
        scan_for_personal_details, "read_profile_name", Mock(return_value="Someone Example")
    )


def scan_push(account_email=ACCOUNT_EMAIL):
    return scan_for_personal_details.scan_for_personal_details(
        "origin", REMOTE_URL, PUSHED_SHAS, account_email
    )


def test_scans_nothing_for_a_private_repository(scan_commits, monkeypatch):
    monkeypatch.setattr(scan_for_personal_details, "is_private_repository", Mock(return_value=True))

    assert scan_push() == 0
    scan_commits.assert_not_called()


def test_returns_the_exit_code_of_the_scan(scan_commits):
    assert scan_push() == SCAN_EXIT_CODE
    scan_commits.assert_called_once_with("origin", PUSHED_SHAS, ANY)


def test_scans_with_a_content_rule_and_a_file_name_rule_for_each_value(scan_commits):
    scan_push()

    rules = scan_commits.call_args.args[2]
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


def test_leaves_out_a_value_that_is_unknown(scan_commits):
    scan_push(account_email="")

    rules = scan_commits.call_args.args[2]
    assert "account-email" not in rules


def test_scans_nothing_when_no_value_is_known(scan_commits, monkeypatch):
    monkeypatch.setattr(scan_for_personal_details, "read_profile_name", Mock(return_value=""))

    assert scan_push(account_email="") == 0
    scan_commits.assert_not_called()
