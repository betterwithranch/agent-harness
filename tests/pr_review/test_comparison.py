from checkout import Checkout
from comparison import Comparison
from pull_request import PullRequest


def test_a_pr_from_the_default_branch_is_found(in_clone, github):
    github.has_open_pulls("octo:main", (3, "release"))
    in_clone.git("checkout", "-q", "main")

    assert Comparison.find(None, Checkout()) == Comparison(
        "origin", "release", None, PullRequest(3, "release", "octo:main")
    )


def test_the_pr_of_the_tracked_branch_is_not_taken(in_clone, github):
    github.has_open_pulls("octo:release", (4, "main"))
    in_clone.git("branch", "--set-upstream-to=origin/release")

    assert Comparison.find(None, Checkout()) == Comparison("origin", "main", None, None)
