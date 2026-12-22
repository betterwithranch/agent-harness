from conftest import git
from report import Report
from repos import Repo
from set_up import locked


def test_one_repository_being_set_up_does_not_block_another(make_repo):
    first, second = Repo(make_repo("first")), Repo(make_repo("second"))

    with locked(first, "session-1"), locked(second, "session-1"):
        pass


def test_a_worktree_removed_and_made_again_has_no_hook_recorded_as_done(
    make_repo, make_hook, tmp_path
):
    hook = make_hook("true")
    repo, tree = make_repo("app"), tmp_path / "tree"
    git(repo, "worktree", "add", "-q", "--detach", str(tree))
    with locked(Repo(tree), "session-1") as record:
        record.add(hook, Report())

    git(repo, "worktree", "remove", str(tree))
    git(repo, "worktree", "add", "-q", "--detach", str(tree))

    with locked(Repo(tree), "session-1") as record:
        assert not record.done(hook)
