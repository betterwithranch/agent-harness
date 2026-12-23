import pytest
from repository import Repository


def test_settings_are_read_as_committed_on_the_default_branch(repo):
    repo.commit_settings({"hooks": {}})
    repo.write(".claude/settings.json", '{"disableAllHooks": true}')

    assert Repository(repo.path).settings("refs/remotes/origin/main") == {"hooks": {}}


def test_a_repository_without_settings_has_none(repo):
    repo.git("commit", "--quiet", "--allow-empty", "--message", "empty")

    assert Repository(repo.path).settings("HEAD") == {}


@pytest.mark.parametrize(
    "change",
    [
        ["commit", "--quiet", "--allow-empty", "--message", "more"],
        ["rm", "--quiet", ".claude/settings.json"],
    ],
)
def test_a_commit_or_an_edit_off_the_default_branch_is_a_change(repo, change):
    repo.commit_settings({})

    repo.git(*change)

    assert Repository(repo.path).has_changes("refs/remotes/origin/main") is True


def test_a_checkout_of_the_default_branch_has_no_changes(repo):
    repo.commit_settings({})

    assert Repository(repo.path).has_changes("refs/remotes/origin/main") is False


def test_default_ref_is_none_without_a_remote_branch(repo):
    assert Repository(repo.path).default_ref() is None
