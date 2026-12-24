import io
import sys
from unittest.mock import Mock

import pytest

import check_outgoing_commits
from outgoing_push import OutgoingPush

PERSONAL_DETAILS = {"a-name": "a value"}
NEW_COMMITS = ["c" * 40]

pytestmark = pytest.mark.usefixtures(
    "hook_input", "new_commits", "is_private_repository", "read_personal_details", "commit_scanner"
)


@pytest.fixture
def hook_input(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    ref_line = f"refs/heads/a {'a' * 40} refs/heads/a {'b' * 40}\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(ref_line))


@pytest.fixture
def new_commits(monkeypatch):
    monkeypatch.setattr(OutgoingPush, "find_new_commits", Mock(return_value=NEW_COMMITS))


@pytest.fixture
def is_private_repository(monkeypatch):
    check = Mock(return_value=False)
    monkeypatch.setattr(check_outgoing_commits, "is_private_repository", check)
    return check


@pytest.fixture
def read_personal_details(monkeypatch):
    read = Mock(return_value=PERSONAL_DETAILS)
    monkeypatch.setattr(check_outgoing_commits, "read_personal_details", read)


@pytest.fixture
def commit_scanner(monkeypatch):
    scanner_class = Mock()
    scanner_class.return_value.scan.return_value = 1
    monkeypatch.setattr(check_outgoing_commits, "CommitScanner", scanner_class)
    return scanner_class


def test_returns_the_result_of_the_scan():
    assert check_outgoing_commits.main() == 1


def test_scans_the_new_commits(commit_scanner):
    check_outgoing_commits.main()

    commit_scanner.return_value.scan.assert_called_once_with(NEW_COMMITS)


def test_asks_about_the_repository_at_the_remote_url(is_private_repository):
    check_outgoing_commits.main()

    is_private_repository.assert_called_once_with("a-url")


def test_forbids_the_personal_details_in_a_public_repository(commit_scanner):
    check_outgoing_commits.main()

    commit_scanner.assert_called_once_with(PERSONAL_DETAILS)


def test_forbids_no_values_in_a_private_repository(is_private_repository, commit_scanner):
    is_private_repository.return_value = True

    check_outgoing_commits.main()

    commit_scanner.assert_called_once_with({})
