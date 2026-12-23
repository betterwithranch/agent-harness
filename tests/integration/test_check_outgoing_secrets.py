from unittest.mock import Mock

import pytest

import check_outgoing_secrets

pytestmark = pytest.mark.usefixtures("hook_input", "new_commits", "find_secrets")


@pytest.fixture
def find_secrets(monkeypatch):
    search = Mock(return_value=1)
    monkeypatch.setattr(check_outgoing_secrets, "find_secrets", search)
    return search


def test_returns_the_result_of_the_search():
    assert check_outgoing_secrets.main() == 1


def test_searches_the_new_commits_for_secrets(find_secrets, new_commits):
    check_outgoing_secrets.main()

    find_secrets.assert_called_once_with(new_commits)
