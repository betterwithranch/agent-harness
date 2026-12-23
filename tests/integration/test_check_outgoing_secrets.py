import io
import sys
from unittest.mock import Mock

import pytest

import check_outgoing_secrets
from outgoing_push import OutgoingPush

PUSHED_SHA = "a" * 40
NEW_COMMITS = ["c" * 40]


@pytest.fixture
def find_secrets(monkeypatch, format_ref_lines):
    monkeypatch.setattr(OutgoingPush, "find_new_commits", Mock(return_value=NEW_COMMITS))
    search = Mock(return_value=1)
    monkeypatch.setattr(check_outgoing_secrets, "find_secrets", search)
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(format_ref_lines(PUSHED_SHA)))
    return search


def test_returns_the_result_of_the_search(find_secrets):
    assert check_outgoing_secrets.main() == 1


def test_searches_the_new_commits_for_secrets(find_secrets):
    check_outgoing_secrets.main()

    find_secrets.assert_called_once_with(NEW_COMMITS)
