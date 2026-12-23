import io
import sys
from unittest.mock import Mock

import pytest

import check_outgoing_personal_details
from outgoing_push import OutgoingPush

PUSHED_SHA = "a" * 40
NEW_COMMITS = ["c" * 40]
PERSONAL_DETAILS = {"a-name": "a value"}


@pytest.fixture(autouse=True)
def hook_input(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    ref_line = f"refs/heads/a {PUSHED_SHA} refs/heads/a {'b' * 40}\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(ref_line))


@pytest.fixture(autouse=True)
def is_private_repository(monkeypatch):
    check = Mock(return_value=False)
    monkeypatch.setattr(check_outgoing_personal_details, "is_private_repository", check)
    return check


@pytest.fixture(autouse=True)
def find_new_commits(monkeypatch):
    monkeypatch.setattr(OutgoingPush, "find_new_commits", Mock(return_value=NEW_COMMITS))


@pytest.fixture(autouse=True)
def read_personal_details(monkeypatch):
    read = Mock(return_value=PERSONAL_DETAILS)
    monkeypatch.setattr(check_outgoing_personal_details, "read_personal_details", read)


@pytest.fixture(autouse=True)
def find_values(monkeypatch):
    search = Mock(return_value=1)
    monkeypatch.setattr(check_outgoing_personal_details, "find_values", search)
    return search


def test_returns_the_result_of_searching_the_new_commits_for_personal_details(find_values):
    assert check_outgoing_personal_details.main() == 1
    find_values.assert_called_once_with(NEW_COMMITS, PERSONAL_DETAILS)


def test_asks_about_the_repository_at_the_remote_url(is_private_repository):
    check_outgoing_personal_details.main()

    is_private_repository.assert_called_once_with("a-url")


def test_passes_a_push_to_a_private_repository(is_private_repository, find_values):
    is_private_repository.return_value = True

    assert check_outgoing_personal_details.main() == 0
    find_values.assert_not_called()
