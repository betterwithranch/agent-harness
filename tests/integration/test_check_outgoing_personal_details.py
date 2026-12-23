from unittest.mock import Mock

import pytest

import check_outgoing_personal_details

PERSONAL_DETAILS = {"a-name": "a value"}

pytestmark = pytest.mark.usefixtures(
    "hook_input", "new_commits", "is_private_repository", "read_personal_details", "commit_scanner"
)


@pytest.fixture
def is_private_repository(monkeypatch):
    check = Mock(return_value=False)
    monkeypatch.setattr(check_outgoing_personal_details, "is_private_repository", check)
    return check


@pytest.fixture
def read_personal_details(monkeypatch):
    read = Mock(return_value=PERSONAL_DETAILS)
    monkeypatch.setattr(check_outgoing_personal_details, "read_personal_details", read)


@pytest.fixture
def commit_scanner(monkeypatch):
    scanner_class = Mock()
    scanner_class.for_personal_details.return_value.scan.return_value = 1
    monkeypatch.setattr(check_outgoing_personal_details, "CommitScanner", scanner_class)
    return scanner_class


def test_returns_the_result_of_the_scan():
    assert check_outgoing_personal_details.main() == 1


def test_scans_for_the_personal_details(commit_scanner):
    check_outgoing_personal_details.main()

    commit_scanner.for_personal_details.assert_called_once_with(PERSONAL_DETAILS)


def test_scans_the_new_commits(commit_scanner, new_commits):
    check_outgoing_personal_details.main()

    commit_scanner.for_personal_details.return_value.scan.assert_called_once_with(new_commits)


def test_asks_about_the_repository_at_the_remote_url(is_private_repository):
    check_outgoing_personal_details.main()

    is_private_repository.assert_called_once_with("a-url")


def test_passes_a_push_to_a_private_repository(is_private_repository):
    is_private_repository.return_value = True

    assert check_outgoing_personal_details.main() == 0
