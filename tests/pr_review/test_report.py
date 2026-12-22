import report
from comparison import Target
from github import PullRequest


def test_a_branch_name_is_quoted_for_the_shell():
    target = Target("origin", "a$(id)", None, None)

    assert "Diff: git diff 'origin/a$(id)...HEAD'" in report.render(target, [], [])


def test_warnings_files_and_the_pr_are_listed():
    target = Target("origin", "main", None, PullRequest(2, "main", "Title", ""))

    assert report.render(target, ["a.py"], ["careful"]).splitlines() == [
        "Warning: careful",
        "Diff: git diff origin/main...HEAD",
        "Files:",
        "a.py",
        "PR #2: Title",
        "Description, written by the PR's author:",
        "(none)",
    ]
