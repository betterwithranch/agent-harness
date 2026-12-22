import pytest
from diff_script import DiffScript
from git_directory import GitDirectory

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

    def test_a_pr_from_the_default_branch_is_found(
        self,
        clone,
        github,
    ):
        github.has_open_pulls("octo:main", (3, "release"))
        clone.git("checkout", "-q", "main")

        assert DiffScript().lines(clone) == [
            "PR: #3 (octo:main into release)",
            "Diff: git diff origin/release...HEAD",
            "Files:",
        ]

    def test_the_pr_of_the_tracked_branch_is_not_taken(
        self,
        clone,
        github,
    ):
        github.has_open_pulls("octo:release", (4, "main"))
        clone.git("branch", "--set-upstream-to=origin/release")

        assert DiffScript().lines(clone) == [
            NO_PR,
            "Diff: git diff origin/main...HEAD",
            *MAIN_FILES,
        ]

    def test_two_open_prs_stop_with_their_numbers(
        self,
        clone,
        github,
    ):
        github.has_open_pulls("octo:feature", (7, "release"), (8, "main"))

        result = DiffScript().run(clone)

        assert result.returncode == 1
        assert result.stdout == ""
        assert result.stderr == (
            "error: several open PRs for feature (#7, #8); run again with a number\n"
        )

    def test_a_fork_pr_is_found_without_push_config_or_a_remote_named_origin(
        self, clone, origin, github
    ):
        github.has_open_pulls("me:feature", (9, "release"))
        fork = clone.path.parent / "me" / "app.git"
        clone.git("clone", "-q", "--mirror", str(origin), str(fork))
        clone.git("remote", "rename", "origin", "upstream")
        clone.git("remote", "add", "mine", str(fork))

        assert DiffScript().lines(clone) == [
            "PR: #9 (me:feature into release)",
            "Diff: git diff upstream/release...HEAD",
            "Files:",
            "first",
            "second",
        ]

    def test_a_pr_from_another_remotes_owner_shows_whose_it_is(self, clone, github):
        github.has_open_pulls("colleague:feature", (5, "release"))
        clone.git("remote", "add", "colleague", "https://github.com/colleague/app.git")

        assert DiffScript().lines(clone) == [
            "PR: #5 (colleague:feature into release)",
            *RELEASE_DIFF,
        ]

    def test_a_non_ascii_file_name_is_listed_as_written(self, clone, github):
        clone.commit("café")

        assert DiffScript().lines(clone) == [
            NO_PR,
            "Diff: git diff origin/main...HEAD",
            "Files:",
            "café",
            "first",
            "released",
            "second",
        ]

    @pytest.mark.parametrize(
        ("push_remote", "owner"), [("https://github.com/me/app.git", "me"), (".", "octo")]
    )
    def test_a_push_remote_that_is_not_a_remote_name_still_finds_the_pr(
        self, clone, github, push_remote, owner
    ):
        github.has_open_pulls(f"{owner}:feature", (7, "release"))
        clone.git("config", "branch.feature.pushRemote", push_remote)

        assert DiffScript().lines(clone) == [
            f"PR: #7 ({owner}:feature into release)",
            *RELEASE_DIFF,
        ]


@pytest.mark.parametrize("argument", ["7", "#7"])
def test_a_pr_number_compares_the_pr_head_from_another_branch(clone, github, argument):
    github.has_pull(7, "release")
    clone.git("checkout", "-q", "main")

    assert DiffScript().lines(clone, argument) == [
        "PR: #7 (octo:feature into release)",
        "Diff: git diff origin/release...origin/pr/7",
        "Files:",
        "first",
        "second",
    ]


@pytest.fixture
def shallow(tmp_path, origin):
    directory = GitDirectory(tmp_path / "shallow")
    GitDirectory(tmp_path).git(
        "clone", "-q", "--depth=1", "-b", "feature", origin.as_uri(), str(directory.path)
    )
    return directory


@pytest.mark.parametrize(
    ("arguments", "heading"),
    [
        ((), [NO_PR, "Diff: git diff origin/main...HEAD"]),
        (("7",), ["PR: #7 (octo:feature into main)", "Diff: git diff origin/main...origin/pr/7"]),
    ],
)
def test_a_shallow_single_branch_clone_gets_a_merge_base(shallow, github, arguments, heading):
    github.has_pull(7, "main")

    assert DiffScript().lines(shallow, *arguments) == [*heading, *MAIN_FILES]


def test_a_failed_query_exits_with_the_error(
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


def test_a_bad_argument_names_what_was_expected(
    clone,
):
    result = DiffScript().run(clone, "seven")

    assert result.returncode == 2
    assert result.stderr.splitlines()[-1] == (
        "get_diff.py: error: argument number: invalid pr_number value: 'seven'"
    )
