import pytest
from checkout import Checkout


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


@pytest.mark.parametrize(
    ("push_remote", "owners"),
    [("https://github.com/me/app.git", {"octo", "me"}), (".", {"octo"})],
)
def test_a_push_remote_that_is_not_a_remote_name_is_read_for_its_owner(
    in_clone, push_remote, owners
):
    in_clone.git("config", "branch.feature.pushRemote", push_remote)

    assert Checkout().possible_push_owners("feature") == owners


def test_a_remote_defined_in_global_config_is_matched(in_clone, tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text('[remote "shared"]\n\turl = https://github.com/other/app.git\n')
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))

    assert Checkout().remote_for("other/app") == "shared"


def test_a_non_ascii_file_name_is_listed_as_written(in_clone):
    in_clone.commit("café")

    assert Checkout().changed_files("HEAD~1...HEAD") == ["café"]
