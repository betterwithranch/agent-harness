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
    [("origin", "octo"), ("https://github.com/me/app.git", "me"), (".", None)],
)
def test_push_owner_follows_the_configured_push_remote(in_clone, push_remote, owner):
    in_clone.git("config", "branch.feature.pushRemote", push_remote)

    assert Checkout().push_owner("feature") == owner
