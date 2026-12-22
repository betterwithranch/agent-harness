import comparison
import pytest
from commands import CommandError
from git_repo import git


def test_without_github_the_remote_default_branch_is_the_base_and_it_says_so(in_clone, github):
    warnings = []

    target = comparison.find_target(None, warnings)

    assert target.revisions == "origin/main...HEAD"
    assert warnings[0].startswith("GitHub could not be queried")


def test_without_github_a_pr_number_is_an_error(in_clone, github):
    with pytest.raises(CommandError):
        comparison.find_target(7, [])


def test_the_only_remote_is_used_when_no_url_matches(in_clone):
    warnings = []

    assert comparison.choose_remote("other/project", warnings) == "origin"
    assert warnings == ["no remote URL matches other/project; used origin"]


def test_several_remotes_and_no_match_is_an_error(in_clone):
    git(in_clone, "remote", "add", "second", "https://example.com/a/b.git")

    with pytest.raises(CommandError, match="no git remote matches"):
        comparison.choose_remote("other/project", [])


def test_failed_fetch_uses_the_base_already_fetched_and_says_so(in_clone, origin):
    origin.rename(origin.with_name("gone.git"))
    warnings = []

    comparison.fetch(comparison.Target("origin", "main", None, None), warnings)

    assert warnings[0].startswith("the fetch failed, so origin/main may be out of date")


@pytest.mark.parametrize(("base", "number"), [("never-fetched", None), ("main", 7)])
def test_failed_fetch_is_an_error_without_a_current_ref(in_clone, origin, base, number):
    origin.rename(origin.with_name("gone.git"))

    with pytest.raises(CommandError):
        comparison.fetch(comparison.Target("origin", base, number, None), [])
