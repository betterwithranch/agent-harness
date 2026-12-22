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
def test_push_owners_include_a_push_url_but_nothing_for_a_dot(in_clone, push_remote, owners):
    in_clone.git("config", "branch.feature.pushRemote", push_remote)

    assert Checkout().possible_push_owners("feature") == owners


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
