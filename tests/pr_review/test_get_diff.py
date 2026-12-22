from io import BytesIO

from diff_script import DiffScript
from get_diff import pr_number, write_report

RELEASE_DIFF = ["Diff: git diff origin/release...HEAD", "Files:", "first", "second"]


class TestCurrentBranch:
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


def test_a_missing_program_exits_with_the_error(clone, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))

    result = DiffScript().run(clone, "7")

    assert result.returncode == 1
    assert result.stderr == "error: [Errno 2] No such file or directory: 'gh'\n"
