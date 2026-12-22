import os
import subprocess
import textwrap

import pytest
from conftest import bare_repository, commit, git
from published_item import PublishedItem
from push import Push

ZEROS = "0" * 40
SHA = "1" * 40


def ref_name():
    return PublishedItem("a branch or tag name", b"refs/heads/next")


def sha(repo, revision):
    return git(repo, "rev-parse", revision).strip()


@pytest.fixture
def push_of(repo, monkeypatch):
    def push_of(local="HEAD", url=None):
        monkeypatch.chdir(repo)
        sha = git(repo, "rev-parse", local).strip()
        url = url or git(repo, "remote", "get-url", "origin").strip()
        line = f"refs/heads/work {sha} refs/heads/next {ZEROS}\n"
        return Push.from_hook_input(url, [line, "\n"])

    return push_of


def test_lists_new_files_names_messages_and_the_ref(repo, push_of):
    commit(repo, "dir/a.txt", "new content", message="why it changed")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("dir/a.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"why it changed\n"),
        PublishedItem("dir/a.txt", b"new content"),
    ]


def test_lists_a_file_under_every_path_it_has(repo, push_of):
    commit(repo, "a.txt", "shared", message="first")
    commit(repo, "b.txt", "shared", message="second")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.name_of("b.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"second\n"),
        PublishedItem.message_of("commit", sha(repo, "HEAD~1"), b"first\n"),
        PublishedItem("a.txt", b"shared"),
        PublishedItem("b.txt", b"shared"),
    ]


def test_lists_a_file_that_a_later_commit_deletes(repo, push_of):
    commit(repo, "a.txt", "short lived", message="add")
    git(repo, "rm", "-q", "a.txt")
    git(repo, "commit", "-qm", "remove")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"remove\n"),
        PublishedItem.message_of("commit", sha(repo, "HEAD~1"), b"add\n"),
        PublishedItem("a.txt", b"short lived"),
    ]


def test_lists_the_new_name_of_a_renamed_file(repo, push_of):
    git(repo, "mv", "readme.txt", "renamed.txt")
    git(repo, "commit", "-qm", "rename")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("renamed.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"rename\n"),
    ]


def test_removing_a_published_file_does_not_publish_its_name(repo, push_of):
    git(repo, "rm", "-q", "readme.txt")
    git(repo, "commit", "-qm", "remove")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"remove\n"),
    ]


def test_editing_a_published_file_does_not_publish_its_name_again(repo, push_of):
    commit(repo, "readme.txt", "edited")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"change\n"),
        PublishedItem("readme.txt", b"edited"),
    ]


def test_a_merge_does_not_list_what_the_destination_has(repo, push_of):
    git(repo, "checkout", "-q", "-b", "feature")
    commit(repo, "mine.txt", "mine", message="mine")
    git(repo, "checkout", "-q", "main")
    commit(repo, "theirs.txt", "theirs", message="theirs")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "-m", "merge", "main")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("mine.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"merge\n"),
        PublishedItem.message_of("commit", sha(repo, "HEAD~1"), b"mine\n"),
        PublishedItem("mine.txt", b"mine"),
    ]


def test_lists_an_annotated_tag_message(repo, push_of):
    git(repo, "tag", "-a", "v1", "-m", "tag notes")

    text = textwrap.dedent(
        """\
        v1
        tag notes
        """
    )
    assert push_of(local="v1").published_items() == [
        ref_name(),
        PublishedItem.message_of("tag", sha(repo, "v1"), text.encode()),
    ]


def test_a_file_that_only_a_tag_holds_is_named_by_its_object(repo, push_of):
    (repo / "loose").write_text("tagged content")
    blob = git(repo, "hash-object", "-w", "loose").strip()
    git(repo, "tag", "blob-tag", blob)

    assert push_of(local="blob-tag").published_items() == [
        ref_name(),
        PublishedItem(f"blob {blob[:7]}", b"tagged content"),
    ]


def test_lists_the_names_in_a_tree_that_a_tag_points_at(repo, push_of):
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

    assert push_of(local="tree-tag").published_items() == [
        ref_name(),
        PublishedItem.name_of("secret-name.txt"),
        PublishedItem("secret-name.txt", b"tagged content"),
    ]


def test_a_file_name_with_a_line_separator_is_listed_whole(repo, push_of):
    commit(repo, "a\u2028b.txt", "new content")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("a\u2028b.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"change\n"),
        PublishedItem("a\u2028b.txt", b"new content"),
    ]


def test_lists_a_long_file_name_that_is_not_utf8(repo, push_of):
    (repo / "a.txt").write_text("new content")
    os.rename(repo / "a.txt", os.fsencode(repo) + b"/" + b"\xff" * 200)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "change")
    path = "\ufffd" * 200

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of(path),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"change\n"),
        PublishedItem(path, b"new content"),
    ]


def test_lists_the_names_of_a_first_commit_when_git_log_hides_them(repo, push_of):
    git(repo, "config", "log.showroot", "false")
    git(repo, "checkout", "-q", "--orphan", "fresh")
    git(repo, "rm", "-qrf", ".")
    commit(repo, "a.txt", "new content")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


def test_lists_signed_commits_when_git_log_shows_signatures(repo, tmp_path, push_of):
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    git(repo, "config", "gpg.format", "ssh")
    git(repo, "config", "user.signingkey", str(key))
    git(repo, "config", "commit.gpgsign", "true")
    git(repo, "config", "log.showSignature", "true")
    commit(repo, "a.txt", "new content")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


def test_a_destination_branch_name_need_not_be_utf8(repo, remote, push_of):
    held = sha(remote, "main").encode()
    (remote / "packed-refs").write_bytes(held + b" refs/heads/caf\xe9\n")
    commit(repo, "a.txt", "new content")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


@pytest.mark.parametrize(
    ("refspec", "remote_name"),
    [("HEAD^{/a b}", "refs/heads/next"), ("refs/heads/work", "refs/heads/a\u00a0b")],
)
def test_reads_the_object_id_and_remote_name_of_a_hook_line_whole(refspec, remote_name):
    push = Push.from_hook_input("unused", [f"{refspec} {SHA} {remote_name} {ZEROS}\n"])

    assert push == Push("unused", (SHA,), (remote_name,))


def test_a_deletion_publishes_nothing():
    line = f"(delete) {ZEROS} refs/heads/old {SHA}\n"

    assert Push.from_hook_input("unused", [line]).published_items() == []


def test_lists_what_is_new_when_the_destination_has_history_this_clone_lacks(
    repo, remote, tmp_path, push_of
):
    commit(repo, "a.txt", "new content")
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", "-b", "main", str(remote), str(other))
    commit(other, "theirs.txt", "from elsewhere")
    git(other, "push", "-q", "origin", "main")

    assert push_of().published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"change\n"),
        PublishedItem("a.txt", b"new content"),
    ]


def test_a_push_elsewhere_lists_what_that_destination_lacks(repo, tmp_path, push_of):
    empty = bare_repository(tmp_path / "public.git")
    commit(repo, "a.txt", "new content", message="add")

    assert push_of(url=str(empty)).published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.name_of("readme.txt"),
        PublishedItem.message_of("commit", sha(repo, "HEAD"), b"add\n"),
        PublishedItem.message_of("commit", sha(repo, "HEAD~1"), b"change\n"),
        PublishedItem("a.txt", b"new content"),
        PublishedItem("readme.txt", b"hello"),
    ]


def test_lists_the_original_of_a_replaced_commit(repo, push_of):
    commit(repo, "a.txt", "original", message="add")
    original = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "checkout", "-q", "-b", "clean", "HEAD~1")
    commit(repo, "a.txt", "cleaned")
    git(repo, "replace", original, "HEAD")

    assert push_of(local=original).published_items() == [
        ref_name(),
        PublishedItem.name_of("a.txt"),
        PublishedItem.message_of("commit", original, b"add\n"),
        PublishedItem("a.txt", b"original"),
    ]
