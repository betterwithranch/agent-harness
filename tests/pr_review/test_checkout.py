import pytest
from checkout import Checkout
from git_directory import GitDirectory


def test_a_remote_defined_in_global_config_is_matched(in_clone, tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text('[remote "shared"]\n\turl = https://github.com/other/app.git\n')
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))

    assert Checkout().remote_for("other/app", "github.com") == "shared"


def test_a_remote_without_a_url_adds_no_owner(in_clone, tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text('[remote "pruned"]\n\tprune = true\n')
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))

    assert Checkout().possible_push_owners("feature", "github.com") == {"octo"}


@pytest.mark.parametrize(
    ("push_remote", "owner"),
    [("https://github.com/me/app.git", "me"), (".", None)],
)
def test_push_owner_follows_the_configured_push_remote(in_clone, push_remote, owner):
    in_clone.git("config", "branch.feature.pushRemote", push_remote)

    assert Checkout().push_owner("feature", "github.com") == owner


@pytest.mark.parametrize(("remote", "owner"), [("origin", "octo"), ("upstream", None)])
def test_a_branch_with_no_remote_of_its_own_gets_an_owner_only_from_origin(in_clone, remote, owner):
    in_clone.git("config", "--unset", "branch.feature.remote")
    if remote != "origin":
        in_clone.git("remote", "rename", "origin", remote)

    assert Checkout().push_owner("feature", "github.com") == owner


def test_a_non_ascii_file_name_is_listed_as_written(in_clone):
    in_clone.commit("caf\u00e9")

    assert Checkout().changed_files("HEAD~1...HEAD") == ["caf\u00e9"]


def test_fetch_gives_a_shallow_single_branch_clone_a_merge_base(tmp_path, origin_url, monkeypatch):
    shallow = GitDirectory(tmp_path / "shallow")
    GitDirectory(tmp_path).git(
        "clone", "-q", "--depth=1", "-b", "feature", origin_url, str(shallow.path)
    )
    monkeypatch.chdir(shallow.path)

    Checkout().fetch("origin", ["main"])

    assert Checkout().changed_files("FETCH_HEAD...HEAD") == ["first", "released", "second"]


def test_the_repositorys_remote_is_found_when_origin_names_another(in_clone):
    in_clone.git("remote", "rename", "origin", "upstream")
    in_clone.git("remote", "add", "origin", "https://github.com/me/app.git")

    assert Checkout().remote_for("Octo/App", "github.com") == "upstream"


def test_a_partial_clones_remote_is_still_found(in_clone):
    in_clone.git("config", "remote.origin.promisor", "true")
    in_clone.git("config", "remote.origin.partialclonefilter", "blob:none")

    assert Checkout().remote_for("octo/app", "github.com") == "origin"


def test_a_push_url_that_is_no_remote_adds_its_owner(in_clone):
    in_clone.git("config", "branch.feature.pushRemote", "https://github.com/me/app.git")

    assert Checkout().possible_push_owners("feature", "github.com") == {"octo", "me"}
