from unittest.mock import Mock

import pytest

import scan_for_personal_details

REMOTE_URL = "a-remote-url"
PUSHED_SHAS = ["a" * 40]
ACCOUNT_EMAIL = "someone@example.invalid"
SCAN_EXIT_CODE = 2


@pytest.fixture
def commit_scan(monkeypatch):
    scan = Mock(return_value=SCAN_EXIT_CODE)
    monkeypatch.setattr(scan_for_personal_details, "scan_outgoing_commits", scan)
    return scan


@pytest.fixture(autouse=True)
def compose_rules(monkeypatch):
    compose = Mock(return_value="some rules")
    monkeypatch.setattr(scan_for_personal_details, "compose_search_rules", compose)
    return compose


@pytest.fixture(autouse=True)
def public_repository(monkeypatch):
    monkeypatch.setattr(
        scan_for_personal_details, "is_private_repository", Mock(return_value=False)
    )


@pytest.fixture(autouse=True)
def profile_name(monkeypatch):
    monkeypatch.setattr(
        scan_for_personal_details, "fetch_profile_name", Mock(return_value="Someone Example")
    )


def scan_push(account_email=ACCOUNT_EMAIL):
    return scan_for_personal_details.scan_for_personal_details(
        "origin", REMOTE_URL, PUSHED_SHAS, account_email
    )


def test_scans_nothing_for_a_private_repository(commit_scan, monkeypatch):
    monkeypatch.setattr(scan_for_personal_details, "is_private_repository", Mock(return_value=True))

    assert scan_push() == 0
    commit_scan.assert_not_called()


def test_returns_the_exit_code_of_the_scan(commit_scan):
    assert scan_push() == SCAN_EXIT_CODE


def test_searches_for_the_account_email_and_the_profile_name(commit_scan, compose_rules):
    scan_push()

    compose_rules.assert_called_once_with(
        {"account-email": ACCOUNT_EMAIL, "full-name": "Someone Example"}
    )
    commit_scan.assert_called_once_with("origin", PUSHED_SHAS, "some rules")


def test_leaves_out_a_value_that_is_unknown(commit_scan, compose_rules):
    scan_push(account_email="")

    compose_rules.assert_called_once_with({"full-name": "Someone Example"})


def test_scans_nothing_when_no_value_is_known(commit_scan, monkeypatch):
    monkeypatch.setattr(scan_for_personal_details, "fetch_profile_name", Mock(return_value=""))

    assert scan_push(account_email="") == 0
    commit_scan.assert_not_called()
