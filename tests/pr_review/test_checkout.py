import pytest
from checkout import Checkout
from git_directory import GitDirectory


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/Octo/App.git",
        "git@github.com:Octo/App.git",
        "ssh://git@github.com/Octo/App/",
    ],
)
def test_full_name_of_ignores_url_form_and_case(url):
    assert Checkout.full_name_of(url) == "octo/app"


def test_a_remote_defined_in_global_config_is_matched(in_clone, tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text('[remote "shared"]\n\turl = https://github.com/other/app.git\n')
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))

    assert Checkout().remote_for("other/app") == "shared"


def test_a_remote_without_a_url_adds_no_owner(in_clone, tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text('[remote "pruned"]\n\tprune = true\n')
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))

    assert Checkout().possible_push_owners("feature") == {"octo"}


@pytest.mark.parametrize(
    ("push_remote", "owner"),
    [("https://github.com/me/app.git", "me"), (".", None)],
)
def test_push_owner_follows_the_configured_push_remote(in_clone, push_remote, owner):
    in_clone.git("config", "branch.feature.pushRemote", push_remote)

    assert Checkout().push_owner("feature") == owner


@pytest.mark.parametrize(("remote", "owner"), [("origin", "octo"), ("upstream", None)])
def test_a_branch_with_no_remote_of_its_own_gets_an_owner_only_from_origin(in_clone, remote, owner):
    in_clone.git("config", "--unset", "branch.feature.remote")
    if remote != "origin":
        in_clone.git("remote", "rename", "origin", remote)

    assert Checkout().push_owner("feature") == owner


def test_a_non_ascii_file_name_is_listed_as_written(in_clone):
    in_clone.commit("caf\u00e9")

    assert Checkout().changed_files("HEAD~1...HEAD") == ["caf\u00e9"]


def test_fetch_gives_a_shallow_single_branch_clone_a_merge_base(tmp_path, origin, monkeypatch):
    shallow = GitDirectory(tmp_path / "shallow")
    GitDirectory(tmp_path).git(
        "clone", "-q", "--depth=1", "-b", "feature", origin.as_uri(), str(shallow.path)
    )
    monkeypatch.chdir(shallow.path)

    Checkout().fetch("origin", ["main"])

    assert Checkout().changed_files("FETCH_HEAD...HEAD") == ["first", "released", "second"]
