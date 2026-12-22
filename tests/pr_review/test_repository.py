import pytest
import repository
from git_repo import git


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/Octo/App.git",
        "git@github.com:octo/app.git",
        "ssh://git@github.com/octo/app/",
    ],
)
def test_owner_and_name_reads_every_url_form(url):
    assert repository.owner_and_name(url) == "octo/app"


def test_push_destination_follows_the_push_remote(in_clone):
    git(in_clone, "remote", "add", "fork", "git@github.com:me/app.git")
    git(in_clone, "config", "branch.feature.pushRemote", "fork")

    assert repository.push_destination() == repository.PushDestination("me", "feature")


def test_detached_head_has_no_push_destination(in_clone):
    git(in_clone, "checkout", "-q", "--detach")

    assert repository.push_destination() is None
