from conftest import git
from repos import Repo, Session


class TestSessionRepos:
    def test_finds_every_repository_under_the_start_directory(self, make_repo, session):
        first, second = make_repo("first"), make_repo("second")

        assert session.repos() == [Repo(first), Repo(second)]

    def test_a_linked_worktree_is_its_own_repository(self, make_repo, session, tmp_path):
        repo = make_repo("app")
        git(repo, "worktree", "add", "-q", str(tmp_path / "tree"))

        assert session.repo_of(tmp_path / "tree" / "file.py") == Repo(tmp_path / "tree")

    def test_the_start_repository_is_left_to_claude_code_outside_a_project_thread(self, make_repo):
        repo = make_repo("app")

        session = Session(root=repo, root_loads_natively=True)

        assert session.repos() == []

    def test_a_worktree_of_the_start_repository_still_runs(self, make_repo, tmp_path):
        repo = make_repo("app")
        git(repo, "worktree", "add", "-q", str(tmp_path / "tree"))

        session = Session(root=repo, root_loads_natively=True)

        assert session.repos() == [Repo(tmp_path / "tree")]

    def test_an_edit_in_the_start_repositorys_worktree_is_left_to_claude_code(
        self, make_repo, tmp_path
    ):
        repo = make_repo("app")
        git(repo, "worktree", "add", "-q", str(tmp_path / "tree"))

        session = Session(root=repo, root_loads_natively=True)

        assert session.repo_of(tmp_path / "tree" / "file.py") is None

    def test_the_start_repository_runs_in_a_project_thread(self, make_repo):
        repo = make_repo("app")

        session = Session(root=repo, root_loads_natively=False)

        assert session.repos() == [Repo(repo)]


class TestRepo:
    def test_settings_come_from_the_default_branch(self, make_repo):
        path = make_repo("app")
        (path / ".claude" / "settings.json").write_text('{"disableAllHooks": true}')

        assert Repo(path).settings("origin/main") == {"hooks": {}}

    def test_a_clean_checkout_has_no_changes(self, make_repo):
        assert not Repo(make_repo("app")).has_changes()

    def test_an_uncommitted_file_is_a_change(self, make_repo):
        path = make_repo("app")
        (path / "new.py").write_text("")

        assert Repo(path).has_changes()

    def test_a_commit_not_on_the_default_branch_is_a_change(self, make_repo):
        path = make_repo("app")
        git(path, "commit", "-qm", "more", "--allow-empty")

        assert Repo(path).has_changes()

    def test_a_checkout_without_a_default_branch_counts_as_changed(self, make_repo):
        path = make_repo("app")
        git(path, "update-ref", "-d", "refs/remotes/origin/main")

        assert Repo(path).has_changes()
