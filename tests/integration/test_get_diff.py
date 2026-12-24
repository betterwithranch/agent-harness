import sys
from unittest.mock import Mock

import get_diff
import pytest
from diff_error import DiffError

REPORT = ["PR: #7 (octo:feature into release)", "Files:", "caf\u00e9"]

pytestmark = pytest.mark.usefixtures("checkout", "repository", "comparison")


@pytest.fixture
def arguments(monkeypatch, request):
    monkeypatch.setattr(sys, "argv", ["get_diff.py", *getattr(request, "param", [])])


@pytest.fixture
def checkout(monkeypatch):
    checkout_class = Mock()
    monkeypatch.setattr(get_diff, "Checkout", checkout_class)
    return checkout_class.return_value


@pytest.fixture
def repository(monkeypatch):
    repository_class = Mock()
    monkeypatch.setattr(get_diff, "GitHubRepository", repository_class)
    return repository_class.current.return_value


@pytest.fixture
def comparison(monkeypatch):
    comparison_class = Mock()
    comparison_class.find.return_value.report.return_value = REPORT
    monkeypatch.setattr(get_diff, "Comparison", comparison_class)
    return comparison_class


@pytest.mark.parametrize(
    ("arguments", "number"),
    [([], None), (["7"], 7), (["#7"], 7)],
    indirect=["arguments"],
)
def test_reviews_the_pr_named_by_the_argument(arguments, number, checkout, repository, comparison):
    get_diff.main()

    comparison.find.assert_called_once_with(number, checkout, repository)


def test_fetches_then_prints_the_report(arguments, checkout, comparison, capsys):
    found = comparison.find.return_value

    assert get_diff.main() == 0
    checkout.fetch.assert_called_once_with(found.remote, found.refspecs)
    assert capsys.readouterr().out == "\n".join(REPORT) + "\n"


@pytest.mark.parametrize("error", [DiffError("no remote"), FileNotFoundError("no gh")])
def test_exits_with_the_error(arguments, comparison, capsys, error):
    comparison.find.side_effect = error

    assert get_diff.main() == 1
    assert capsys.readouterr() == ("", f"error: {error}\n")
