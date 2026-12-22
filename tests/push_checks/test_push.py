import os
import subprocess

import pytest
from conftest import bare_repository, commit, git
from published_item import PublishedItem
from push import Push

ZEROS = "0" * 40
SHA = "1" * 40


def ref_name():
    return PublishedItem("a branch or tag name", b"refs/heads/next")


def name(path):
    return PublishedItem(f"the name of {path}", path.encode())


def message(repo, revision, text):
    kind = git(repo, "cat-file", "-t", revision).strip()
    sha = git(repo, "rev-parse", revision).strip()
    return PublishedItem(f"the message of {kind} {sha[:7]}", text)


@pytest.fixture
def published(repo, monkeypatch):
    def published(local="HEAD", url=None):
        monkeypatch.chdir(repo)
        sha = git(repo, "rev-parse", local).strip()
        url = url or git(repo, "remote", "get-url", "origin").strip()
        line = f"refs/heads/work {sha} refs/heads/next {ZEROS}\n"
        return Push.from_hook_input(url, [line, "\n"]).published_items()

    return published


def test_lists_new_files_names_messages_and_the_ref(repo, published):
    commit(repo, "dir/a.txt", "new content", message="why it changed")

    assert published() == [
        ref_name(),
        name("dir/a.txt"),
        message(repo, "HEAD", b"why it changed\n"),
        PublishedItem("dir/a.txt", b"new content"),
    ]


def test_lists_a_file_under_every_path_it_has(repo, published):
    commit(repo, "a.txt", "shared", message="first")
    commit(repo, "b.txt", "shared", message="second")

    assert published() == [
        ref_name(),
        name("a.txt"),
        name("b.txt"),
        message(repo, "HEAD", b"second\n"),
        message(repo, "HEAD~1", b"first\n"),
        PublishedItem("a.txt", b"shared"),
        PublishedItem("b.txt", b"shared"),
    ]


def test_lists_a_file_that_a_later_commit_deletes(repo, published):
    commit(repo, "a.txt", "short lived", message="add")
    git(repo, "rm", "-q", "a.txt")
    git(repo, "commit", "-qm", "remove")

    assert published() == [
        ref_name(),
        name("a.txt"),
        message(repo, "HEAD", b"remove\n"),
        message(repo, "HEAD~1", b"add\n"),
        PublishedItem("a.txt", b"short lived"),
    ]


def test_lists_the_new_name_of_a_renamed_file(repo, published):
    git(repo, "mv", "readme.txt", "renamed.txt")
    git(repo, "commit", "-qm", "rename")

    assert published() == [ref_name(), name("renamed.txt"), message(repo, "HEAD", b"rename\n")]


def test_removing_a_published_file_does_not_publish_its_name(repo, published):
    git(repo, "rm", "-q", "readme.txt")
    git(repo, "commit", "-qm", "remove")

    assert published() == [ref_name(), message(repo, "HEAD", b"remove\n")]


def test_editing_a_published_file_does_not_publish_its_name_again(repo, published):
    commit(repo, "readme.txt", "edited")

    assert published() == [
        ref_name(),
        message(repo, "HEAD", b"change\n"),
        PublishedItem("readme.txt", b"edited"),
    ]


def test_a_merge_does_not_list_what_the_destination_has(repo, published):
    git(repo, "checkout", "-q", "-b", "feature")
    commit(repo, "mine.txt", "mine", message="mine")
    git(repo, "checkout", "-q", "main")
    commit(repo, "theirs.txt", "theirs", message="theirs")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "-m", "merge", "main")

    assert published() == [
        ref_name(),
        name("mine.txt"),
        message(repo, "HEAD", b"merge\n"),
        message(repo, "HEAD~1", b"mine\n"),
        PublishedItem("mine.txt", b"mine"),
    ]


def test_lists_an_annotated_tag_message(repo, published):
    git(repo, "tag", "-a", "v1", "-m", "tag notes")

    assert published(local="v1") == [ref_name(), message(repo, "v1", b"tag notes\n")]


def test_a_file_that_only_a_tag_holds_is_named_by_its_object(repo, published):
    (repo / "loose").write_text("tagged content")
    blob = git(repo, "hash-object", "-w", "loose").strip()
    git(repo, "tag", "blob-tag", blob)

    assert published(local="blob-tag") == [
        ref_name(),
        PublishedItem(f"blob {blob[:7]}", b"tagged content"),
    ]


def test_lists_the_names_in_a_tree_that_a_tag_points_at(repo, published):
    (repo / "loose").write_text("tagged content")
    blob = git(repo, "hash-object", "-w", "loose").strip()
    tree = subprocess.run(
        ["git", "-C", str(repo), "mktree"],
        input=f"100644 blob {blob}\tsecret-name.txt\n",
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    git(repo, "tag", "tree-tag", tree)

    assert published(local="tree-tag") == [
        ref_name(),
        name("secret-name.txt"),
        PublishedItem("secret-name.txt", b"tagged content"),
    ]


def test_a_file_name_with_a_line_separator_is_listed_whole(repo, published):
    commit(repo, "a\u2028b.txt", "new content")

    assert published() == [
        ref_name(),
        name("a\u2028b.txt"),
        message(repo, "HEAD", b"change\n"),
        PublishedItem("a\u2028b.txt", b"new content"),
    ]


def test_lists_a_long_file_name_that_is_not_utf8(repo, published):
    (repo / "a.txt").write_text("new content")
    os.rename(repo / "a.txt", os.fsencode(repo) + b"/" + b"\xff" * 200)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "change")
    path = "\ufffd" * 200

    assert published() == [
        ref_name(),
        name(path),
        message(repo, "HEAD", b"change\n"),
        PublishedItem(path, b"new content"),
    ]


def test_lists_the_names_of_a_first_commit_when_git_log_hides_them(repo, published):
    git(repo, "config", "log.showroot", "false")
    git(repo, "checkout", "-q", "--orphan", "fresh")
    git(repo, "rm", "-qrf", ".")
    commit(repo, "a.txt", "new content")

    assert published() == [
        ref_name(),
        name("a.txt"),
        message(repo, "HEAD", b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


def test_lists_signed_commits_when_git_log_shows_signatures(repo, tmp_path, published):
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    git(repo, "config", "gpg.format", "ssh")
    git(repo, "config", "user.signingkey", str(key))
    git(repo, "config", "commit.gpgsign", "true")
    git(repo, "config", "log.showSignature", "true")
    commit(repo, "a.txt", "new content")

    assert published() == [
        ref_name(),
        name("a.txt"),
        message(repo, "HEAD", b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


def test_a_destination_branch_name_need_not_be_utf8(repo, remote, published):
    sha = git(remote, "rev-parse", "main").strip().encode()
    (remote / "packed-refs").write_bytes(sha + b" refs/heads/caf\xe9\n")
    commit(repo, "a.txt", "new content")

    assert published() == [
        ref_name(),
        name("a.txt"),
        message(repo, "HEAD", b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


@pytest.mark.parametrize(
    ("refspec", "remote_name"),
    [("HEAD^{/a b}", "refs/heads/next"), ("refs/heads/work", "refs/heads/a\u00a0b")],
)
def test_a_blank_character_does_not_split_a_hook_line(refspec, remote_name):
    push = Push.from_hook_input("unused", [f"{refspec} {SHA} {remote_name} {ZEROS}\n"])

    assert [(ref.local_sha, ref.remote_name) for ref in push.refs] == [(SHA, remote_name)]


def test_a_deletion_publishes_nothing():
    line = f"(delete) {ZEROS} refs/heads/old {SHA}\n"

    assert Push.from_hook_input("unused", [line]).published_items() == []


def test_leaves_out_history_the_destination_has_but_this_clone_never_fetched(
    repo, remote, tmp_path, published
):
    commit(repo, "a.txt", "new content")
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", "-b", "main", str(remote), str(other))
    commit(other, "theirs.txt", "from elsewhere")
    git(other, "push", "-q", "origin", "main")

    assert published() == [
        ref_name(),
        name("a.txt"),
        message(repo, "HEAD", b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


def test_a_push_elsewhere_lists_what_that_destination_lacks(repo, tmp_path, published):
    empty = bare_repository(tmp_path / "public.git")
    commit(repo, "a.txt", "new content", message="add")

    assert published(url=str(empty)) == [
        ref_name(),
        name("a.txt"),
        name("readme.txt"),
        message(repo, "HEAD", b"add\n"),
        message(repo, "HEAD~1", b"change\n"),
        PublishedItem("a.txt", b"new content"),
        PublishedItem("readme.txt", b"hello"),
    ]


def test_lists_the_original_of_a_replaced_commit(repo, published):
    commit(repo, "a.txt", "original", message="add")
    original = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "checkout", "-q", "-b", "clean", "HEAD~1")
    commit(repo, "a.txt", "cleaned")
    git(repo, "replace", original, "HEAD")

    assert published(local=original) == [
        ref_name(),
        name("a.txt"),
        message(repo, original, b"add\n"),
        PublishedItem("a.txt", b"original"),
    ]
