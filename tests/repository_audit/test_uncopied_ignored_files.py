from unittest.mock import Mock

import pytest

from repository_audit import uncopied_ignored_files


@pytest.fixture
def list_git_output_lines(monkeypatch):
    lines = Mock()
    monkeypatch.setattr(uncopied_ignored_files, "list_git_output_lines", lines)
    return lines


def test_lists_the_ignored_files_worktreeinclude_does_not_copy(tmp_path, list_git_output_lines):
    (tmp_path / ".worktreeinclude").touch()
    list_git_output_lines.side_effect = [["b.json", ".env", "a.json"], [".env"]]

    assert uncopied_ignored_files.find_uncopied_ignored_files(tmp_path) == ["a.json", "b.json"]


def test_lists_the_rest_of_an_ignored_folder_that_is_partly_copied(tmp_path, list_git_output_lines):
    (tmp_path / ".worktreeinclude").touch()
    list_git_output_lines.side_effect = [
        ["config/"],
        ["config/copied.key"],
        ["config/copied.key", "config/left.key"],
    ]

    assert uncopied_ignored_files.find_uncopied_ignored_files(tmp_path) == ["config/left.key"]


def test_lists_every_ignored_file_without_a_worktreeinclude(tmp_path, list_git_output_lines):
    list_git_output_lines.return_value = [".env"]

    assert uncopied_ignored_files.find_uncopied_ignored_files(tmp_path) == [".env"]
