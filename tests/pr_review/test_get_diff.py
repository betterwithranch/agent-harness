from io import BytesIO

from diff_script import DiffScript
from get_diff import pr_number, report_lines, write_report

RELEASE_DIFF = ["Diff: git diff origin/release...HEAD", "Files:", "first", "second"]
MAIN_FILES = ["Files:", "first", "released", "second"]
NO_PR = (
    "PR: none found for the current branch, so the base is main. "
    "If it has one, run again with its number."
)


class TestCurrentBranch:
    def test_no_open_pr_includes_unpushed_commits_against_the_default_branch(self, clone, github):
        clone.commit("unpushed")

        assert DiffScript().lines(clone) == [
            NO_PR,
            "Diff: git diff origin/main...HEAD",
            *MAIN_FILES,
            "unpushed",
        ]

    def test_the_open_pr_supplies_the_base(
        self,
        clone,
        github,
    ):
        github.has_open_pulls("octo:feature", (7, "release"))

        assert DiffScript().lines(clone) == ["PR: #7 (octo:feature into release)", *RELEASE_DIFF]


def test_a_failed_gh_command_exits_with_the_error(
    clone,
    github,
):
    result = DiffScript().run(clone, "7")

    endpoint = "repos/{owner}/{repo}/pulls/7"
    query = r"""'"\(.number) \(.base.ref) \(.head.label)"'"""
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == (
        f"error: `gh api '{endpoint}' --jq {query}` failed: no response for {endpoint}\n"
    )


def test_a_pr_number_lists_the_prs_files_from_another_branch(clone, github):
    github.has_pull(7, "release")
    clone.git("checkout", "-q", "main")

    assert DiffScript().lines(clone, "7") == [
        "PR: #7 (octo:feature into release)",
        "Diff: git diff origin/release...refs/pr-review/7",
        "Files:",
        "first",
        "second",
    ]


def test_a_pr_number_may_start_with_a_hash():
    assert pr_number("#7") == 7


def test_the_report_is_written_as_utf_8():
    stream = BytesIO()

    write_report(stream, ["\u65e5"])

    assert stream.getvalue() == b"\xe6\x97\xa5\n"


def test_the_report_lists_notes_before_a_shell_quoted_diff_command():
    assert report_lines("summary", ["note"], "origin/a;b...HEAD", ["first"]) == [
        "summary",
        "note",
        "Diff: git diff 'origin/a;b...HEAD'",
        "Files:",
        "first",
    ]


def test_an_empty_diff_says_why_no_files_are_listed():
    assert report_lines("summary", [], "origin/main...HEAD", [])[-1] == (
        "(none: the head adds nothing to the base)"
    )


def test_uncommitted_changes_are_reported_as_not_reviewed(clone, github):
    (clone.path / "untracked").write_text("new")

    assert DiffScript().lines(clone)[1] == "Not reviewed: uncommitted changes in this checkout."
