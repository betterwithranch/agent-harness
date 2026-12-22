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


def paths(items):
    return [item.path for item in items]


@pytest.mark.parametrize("refspec", ["refs/heads/work", "HEAD^{/a b}"])
def test_lists_new_files_names_messages_and_the_ref(repo, published, refspec):
    commit(repo, "dir/a.txt", "new content", message="why it changed")

    found = contents(published(refspec=refspec))

    assert {b"new content", b"why it changed\n", b"refs/heads/next", b"dir/a.txt"} <= set(found)
    assert b"hello" not in found


def test_lists_a_file_under_every_path_it_has(repo, published):
    commit(repo, "a.txt", "shared")
    commit(repo, "b.txt", "shared")

    assert {item.path for item in published() if item.content == b"shared"} == {"a.txt", "b.txt"}


def test_lists_a_file_that_a_later_commit_deletes(repo, published):
    commit(repo, "a.txt", "short lived")
    git(repo, "rm", "-q", "a.txt")
    git(repo, "commit", "-qm", "remove")

    assert b"short lived" in contents(published())


def test_lists_the_new_name_of_a_renamed_file(repo, published):
    git(repo, "mv", "readme.txt", "renamed.txt")
    git(repo, "commit", "-qm", "rename")

    assert "renamed.txt" in paths(published())


def test_removing_a_published_file_does_not_publish_its_name(repo, published):
    git(repo, "rm", "-q", "readme.txt")
    git(repo, "commit", "-qm", "remove")

    assert "readme.txt" not in paths(published())


def test_a_merge_does_not_list_names_the_destination_has(repo, published):
    git(repo, "checkout", "-q", "-b", "feature")
    commit(repo, "mine.txt", "mine")
    git(repo, "checkout", "-q", "main")
    commit(repo, "theirs.txt", "theirs")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-edit", "main")

    found = paths(published())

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
