import subprocess

import pytest
from conftest import bare_repository, commit, git
from push import Push

ZEROS = "0" * 40


@pytest.fixture
def published(repo, monkeypatch):
    def published(local="HEAD", url=None, refspec="refs/heads/work"):
        monkeypatch.chdir(repo)
        sha = git(repo, "rev-parse", local).strip()
        url = url or git(repo, "remote", "get-url", "origin").strip()
        line = f"{refspec} {sha} refs/heads/next {ZEROS}\n"
        return Push.from_hook_input(url, [line, "\n"]).published_items()

    return published


def contents(items):
    return [item.content for item in items]


def labels(items):
    return [item.label for item in items]


@pytest.mark.parametrize("refspec", ["refs/heads/work", "HEAD^{/a b}"])
def test_lists_new_files_names_messages_and_the_ref(repo, published, refspec):
    commit(repo, "dir/a.txt", "new content", message="why it changed")

    found = contents(published(refspec=refspec))

    assert {b"new content", b"why it changed\n", b"refs/heads/next", b"dir/a.txt"} <= set(found)
    assert b"hello" not in found


def test_lists_a_file_under_every_path_it_has(repo, published):
    commit(repo, "a.txt", "shared")
    commit(repo, "b.txt", "shared")

    assert {item.label for item in published() if item.content == b"shared"} == {"a.txt", "b.txt"}


def test_lists_a_file_that_a_later_commit_deletes(repo, published):
    commit(repo, "a.txt", "short lived")
    git(repo, "rm", "-q", "a.txt")
    git(repo, "commit", "-qm", "remove")

    assert b"short lived" in contents(published())


def test_lists_the_new_name_of_a_renamed_file(repo, published):
    git(repo, "mv", "readme.txt", "renamed.txt")
    git(repo, "commit", "-qm", "rename")

    assert "the name of renamed.txt" in labels(published())


def test_removing_a_published_file_does_not_publish_its_name(repo, published):
    git(repo, "rm", "-q", "readme.txt")
    git(repo, "commit", "-qm", "remove")

    assert "the name of readme.txt" not in labels(published())


def test_a_merge_does_not_list_names_the_destination_has(repo, published):
    git(repo, "checkout", "-q", "-b", "feature")
    commit(repo, "mine.txt", "mine")
    git(repo, "checkout", "-q", "main")
    commit(repo, "theirs.txt", "theirs")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-edit", "main")

    found = labels(published())

    assert "mine.txt" in found
    assert "theirs.txt" not in found


def test_lists_an_annotated_tag_message(repo, published):
    git(repo, "tag", "-a", "v1", "-m", "tag notes")

    assert b"tag notes\n" in contents(published(local="v1"))


def test_a_file_that_only_a_tag_holds_is_named_by_its_object(repo, published):
    (repo / "loose").write_text("tagged content")
    blob = git(repo, "hash-object", "-w", "loose").strip()
    git(repo, "tag", "blob-tag", blob)

    labels = {item.content: item.label for item in published(local="blob-tag")}

    assert labels[b"tagged content"] == f"blob {blob[:7]}"


def test_lists_the_message_of_a_merged_signed_tag(repo, tmp_path, published):
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    git(repo, "config", "gpg.format", "ssh")
    git(repo, "config", "user.signingkey", str(key))
    git(repo, "checkout", "-q", "-b", "side")
    commit(repo, "side.txt", "side")
    git(repo, "tag", "-s", "v1", "-m", "inside the tag")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "custom merge message", "v1")
    git(repo, "tag", "-d", "v1")

    messages = b"".join(contents(published()))

    assert b"inside the tag" in messages
    assert b"tagger" not in messages


def test_a_file_name_with_a_line_separator_is_listed(repo, published):
    commit(repo, "a\u2028b.txt", "new content")

    assert "a\u2028b.txt" in labels(published())


def test_a_destination_branch_name_need_not_be_utf8(repo, remote, published):
    sha = git(remote, "rev-parse", "main").strip().encode()
    (remote / "packed-refs").write_bytes(sha + b" refs/heads/caf\xe9\n")
    commit(repo, "a.txt", "new content")

    assert b"new content" in contents(published())


def test_a_blank_character_in_a_branch_name_leaves_nothing_out(repo, published):
    commit(repo, "a.txt", "new content")

    assert b"new content" in contents(published(refspec="refs/heads/a\u00a0b"))


def test_lists_the_names_in_a_tree_that_a_tag_points_at(repo, published):
    (repo / "loose").write_text("tagged content")
    blob = git(repo, "hash-object", "-w", "loose").strip()
    listing = f"100644 blob {blob}\tsecret-name.txt\n"
    tree = subprocess.run(
        ["git", "-C", str(repo), "mktree"],
        input=listing,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    git(repo, "tag", "tree-tag", tree)

    assert "the name of secret-name.txt" in labels(published(local="tree-tag"))


def test_editing_a_published_file_does_not_publish_its_name_again(repo, published):
    commit(repo, "readme.txt", "edited")

    assert "the name of readme.txt" not in labels(published())


def test_a_deletion_publishes_nothing():
    line = f"(delete) {ZEROS} refs/heads/old {'1' * 40}\n"

    assert Push.from_hook_input("unused", [line]).published_items() == []


def test_leaves_out_history_the_destination_has_but_this_clone_never_fetched(
    repo, remote, tmp_path, published
):
    commit(repo, "a.txt", "new content")
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", "-b", "main", str(remote), str(other))
    commit(other, "theirs.txt", "from elsewhere")
    git(other, "push", "-q", "origin", "main")

    found = contents(published())

    assert b"new content" in found
    assert b"hello" not in found


def test_a_push_elsewhere_lists_what_that_destination_lacks(repo, tmp_path, published):
    empty = bare_repository(tmp_path / "public.git")
    commit(repo, "a.txt", "new content")

    assert {b"hello", b"new content"} <= set(contents(published(url=str(empty))))


def test_lists_the_original_of_a_replaced_commit(repo, published):
    commit(repo, "a.txt", "original")
    original = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "checkout", "-q", "-b", "clean", "HEAD~1")
    commit(repo, "a.txt", "cleaned")
    git(repo, "replace", original, "HEAD")

    assert b"original" in contents(published(local=original))
