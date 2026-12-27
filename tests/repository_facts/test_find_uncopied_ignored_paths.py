from unittest.mock import Mock

import pytest

from repository_facts import find_uncopied_ignored_paths


@pytest.fixture
def list_git_output_lines(monkeypatch):
    listing = Mock()
    monkeypatch.setattr(find_uncopied_ignored_paths, "list_git_output_lines", listing)
    return listing


def test_lists_the_ignored_paths_worktreeinclude_does_not_copy(tmp_path, list_git_output_lines):
    (tmp_path / ".worktreeinclude").touch()
    list_git_output_lines.side_effect = [["b.json", ".env", "a.json"], [".env"]]

    assert find_uncopied_ignored_paths.find_uncopied_ignored_paths(tmp_path) == ["a.json", "b.json"]


def test_lists_the_rest_of_an_ignored_folder_that_is_partly_copied(tmp_path, list_git_output_lines):
    (tmp_path / ".worktreeinclude").touch()
    list_git_output_lines.side_effect = [
        ["config/"],
        ["config/copied.key"],
        ["config/copied.key", "config/uncopied.key"],
    ]

    assert find_uncopied_ignored_paths.find_uncopied_ignored_paths(tmp_path) == [
        "config/uncopied.key"
    ]


def test_lists_every_ignored_path_without_a_worktreeinclude(tmp_path, list_git_output_lines):
    list_git_output_lines.return_value = [".env"]

    assert find_uncopied_ignored_paths.find_uncopied_ignored_paths(tmp_path) == [".env"]
