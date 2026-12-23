import pytest

from repo_hooks import Repository


def test_committed_settings_ignore_the_working_tree(repo):
    repo.commit_settings({"hooks": {}})
    repo.write(".claude/settings.json", '{"disableAllHooks": true}')

    assert Repository(repo.path).committed_settings("HEAD") == '{"hooks": {}}'


def test_committed_settings_are_read_through_a_symbolic_link(repo):
    repo.commit_settings({"hooks": {}})
    repo.git("mv", ".claude", "shared")
    (repo.path / ".claude").symlink_to("shared")
    repo.git("add", ".claude")
    repo.git("commit", "--quiet", "--message", "link")

    assert Repository(repo.path).committed_settings("HEAD") == '{"hooks": {}}'


def test_committed_settings_that_link_to_nothing_are_an_error(repo):
    (repo.path / ".claude").symlink_to("nowhere")
    repo.git("add", ".claude")
    repo.git("commit", "--quiet", "--message", "dangling")

    with pytest.raises(OSError, match="does not lead to a file"):
        Repository(repo.path).committed_settings("HEAD")


def test_a_repository_without_settings_has_none(repo):
    repo.git("commit", "--quiet", "--allow-empty", "--message", "empty")

    assert Repository(repo.path).committed_settings("HEAD") == ""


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


def test_a_new_file_is_a_change_when_git_status_hides_untracked_files(repo):
    repo.commit_settings({})
    repo.git("config", "status.showUntrackedFiles", "no")

    repo.write("new.py", "")

    assert Repository(repo.path).has_changes("refs/remotes/origin/main") is True


def test_a_checkout_of_the_default_branch_has_no_changes(repo):
    repo.commit_settings({})

    assert Repository(repo.path).has_changes("refs/remotes/origin/main") is False


def test_default_ref_is_none_without_a_remote_branch(repo):
    assert Repository(repo.path).default_ref() is None
