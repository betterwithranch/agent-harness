import pytest
from conftest import git
from repos import GitError, Repo


class TestSessionRepos:
    def test_finds_every_repository_directly_inside_the_start_directory(self, make_repo, session):
        first, second = make_repo("first"), make_repo("second")

        assert session.repos() == [Repo(first), Repo(second)]

    def test_a_linked_worktree_is_its_own_repository(self, make_repo, session, tmp_path):
        repo = make_repo("app")
        git(repo, "worktree", "add", "-q", str(tmp_path / "tree"))

        assert session.repo_of(tmp_path / "tree" / "file.py") == Repo(tmp_path / "tree")

    def test_repos_lists_only_the_worktrees_of_a_natively_loaded_start_checkout(
        self, make_repo, make_session, tmp_path
    ):
        repo = make_repo("app")
        git(repo, "worktree", "add", "-q", str(tmp_path / "tree"))

        assert make_session(repo).repos() == [Repo(tmp_path / "tree")]

    def test_an_edit_in_a_natively_loaded_repositorys_worktree_is_left_to_claude_code(
        self, make_repo, make_session, tmp_path
    ):
        repo = make_repo("app")
        git(repo, "worktree", "add", "-q", str(tmp_path / "tree"))

        assert make_session(repo).repo_of(tmp_path / "tree" / "file.py") is None

    def test_repos_includes_the_start_checkout_in_a_project_thread(self, make_repo, make_session):
        repo = make_repo("app")

        assert make_session(repo, project_thread=True).repos() == [Repo(repo)]


class TestRepo:
    def test_settings_are_read_as_committed_at_the_ref(self, make_repo):
        path = make_repo("app")
        (path / ".claude" / "settings.json").write_text('{"disableAllHooks": true}')

        assert Repo(path).settings("refs/remotes/origin/main") == {"hooks": {}}

    def test_settings_are_read_through_a_symbolic_link(self, make_repo):
        path = make_repo("app")
        git(path, "mv", ".claude", "shared")
        (path / ".claude").symlink_to("shared")
        git(path, "add", ".claude")
        git(path, "commit", "-qm", "link")

        assert Repo(path).settings("HEAD") == {"hooks": {}}

    def test_a_settings_link_out_of_the_repository_is_an_error(self, make_repo):
        path = make_repo("app")
        git(path, "rm", "-rq", ".claude")
        (path / ".claude").symlink_to("/elsewhere")
        git(path, "add", ".claude")
        git(path, "commit", "-qm", "link")

        with pytest.raises(GitError, match="links outside the repository"):
            Repo(path).settings("HEAD")

    @pytest.mark.parametrize("content", ["", " \t "])
    def test_blank_committed_settings_are_no_settings(self, make_repo, content):
        path = make_repo("app")
        (path / ".claude" / "settings.json").write_text(content)
        git(path, "commit", "-qam", "blank")

        assert Repo(path).settings("HEAD") == {}

    @pytest.mark.parametrize("target", ["elsewhere", "nowhere"])
    def test_settings_that_lead_to_no_file_are_no_settings(self, make_repo, target):
        path = make_repo("app")
        git(path, "rm", "-rq", ".claude")
        (path / "elsewhere").mkdir()
        (path / "elsewhere" / "other.json").write_text("{}")
        (path / ".claude").symlink_to(target)
        git(path, "add", "-A")
        git(path, "commit", "-qm", "link")

        assert Repo(path).settings("HEAD") == {}

    def test_a_file_in_place_of_the_settings_directory_is_no_settings(self, make_repo):
        path = make_repo("app")
        git(path, "rm", "-rq", ".claude")
        (path / ".claude").write_text("x")
        git(path, "add", ".claude")
        git(path, "commit", "-qm", "file")

        assert Repo(path).settings("HEAD") == {}

    def test_a_new_file_is_a_change_when_git_status_hides_untracked_files(self, make_repo):
        path = make_repo("app")
        git(path, "config", "status.showUntrackedFiles", "no")
        (path / "new.py").write_text("")

        assert Repo(path).has_changes("refs/remotes/origin/main")

    def test_a_commit_not_on_the_default_branch_is_a_change(self, make_repo):
        path = make_repo("app")
        git(path, "commit", "-qm", "more", "--allow-empty")

        assert Repo(path).has_changes("refs/remotes/origin/main")

    def test_a_linked_worktree_inside_a_checkout_is_not_a_change_to_it(self, make_repo):
        path = make_repo("app")
        git(path, "worktree", "add", "-q", str(path / "trees" / "one"))

        assert not Repo(path).has_changes("refs/remotes/origin/main")

    @pytest.mark.parametrize("tag", ["origin/main", "refs/remotes/origin/HEAD"])
    def test_a_tag_named_like_a_default_branch_does_not_stand_in_for_it(self, make_repo, tag):
        path = make_repo("app")
        git(path, "tag", tag)

        assert Repo(path).default_ref() == "refs/remotes/origin/main"
