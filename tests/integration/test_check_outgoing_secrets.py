from unittest.mock import Mock

import pytest

import check_outgoing_secrets

pytestmark = pytest.mark.usefixtures("hook_input", "new_commits", "commit_scanner")


@pytest.fixture
def commit_scanner(monkeypatch):
    scanner_class = Mock()
    scanner_class.for_secrets.return_value.scan.return_value = 1
    monkeypatch.setattr(check_outgoing_secrets, "CommitScanner", scanner_class)
    return scanner_class


def test_returns_the_result_of_the_scan():
    assert check_outgoing_secrets.main() == 1


def test_scans_the_new_commits_for_secrets(commit_scanner, new_commits):
    check_outgoing_secrets.main()

    commit_scanner.for_secrets.return_value.scan.assert_called_once_with(new_commits)
