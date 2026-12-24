import subprocess
from unittest.mock import Mock

import pytest
from checkout import Checkout

ORIGIN = (
    "origin\thttps://github.com/octo/app.git (fetch)\n"
    "origin\thttps://github.com/octo/app.git (push)\n"
)


@pytest.fixture
def run_git(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    return run


def git_output(stdout):
    return subprocess.CompletedProcess("git", 0, stdout=stdout)


@pytest.mark.parametrize(
    "listing",
    [
        "shared\thttps://github.com/other/app.git (fetch)\n",
        "pruned\t\nshared\thttps://github.com/other/app.git (fetch)\n",
        "shared\thttps://github.com/other/app.git (fetch) [blob:none]\n",
    ],
    ids=["only remote", "beside a remote without a url", "partial clone"],
)
def test_the_remote_of_a_repository_is_found(run_git, listing):
    run_git.return_value = git_output(listing)

    assert Checkout().remote_for("Other/App", "github.com") == "shared"


@pytest.mark.parametrize(
    ("push_remote", "owner"),
    [("https://github.com/me/app.git", "me"), (".", None), ("", "octo")],
    ids=["a url", "the local repository", "none, so origin"],
)
def test_push_owner_follows_the_push_remote(run_git, push_remote, owner):
    run_git.side_effect = [git_output(ORIGIN), git_output(push_remote)]

    assert Checkout().push_owner("feature", "github.com") == owner


def test_changed_files_are_listed_with_non_ascii_names_as_written(run_git):
    run_git.return_value = git_output("first\nsecond\n")

    assert Checkout().changed_files("main...HEAD") == ["first", "second"]
    assert run_git.call_args.args[0] == [
        "git",
        "-c",
        "core.quotepath=off",
        "diff",
        "--name-only",
        "main...HEAD",
    ]


@pytest.mark.parametrize(("is_shallow", "options"), [("true", ["--unshallow"]), ("false", [])])
def test_fetch_unshallows_only_a_shallow_clone(run_git, is_shallow, options):
    run_git.return_value = git_output(is_shallow)

    Checkout().fetch("origin", ["main"])

    assert run_git.call_args.args[0] == ["git", "fetch", *options, "origin", "main"]
