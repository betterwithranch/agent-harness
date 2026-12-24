from pathlib import Path

from repository_facts.git import list_git_output_lines


def find_uncopied_ignored_paths(repository_path: Path) -> list[str]:
    ignored_paths = _list_ignored_paths(repository_path, "--exclude-standard", "--directory")
    copied_paths = set()
    if (repository_path / ".worktreeinclude").exists():
        copied_paths = set(_list_ignored_paths(repository_path, "--exclude-from=.worktreeinclude"))
    uncopied_paths = []
    for ignored_path in ignored_paths:
        is_folder = ignored_path.endswith("/")
        if is_folder and any(path.startswith(ignored_path) for path in copied_paths):
            uncopied_paths += _list_ignored_paths(
                repository_path, "--exclude-standard", "--", ignored_path
            )
        else:
            uncopied_paths.append(ignored_path)
    return sorted(set(uncopied_paths) - copied_paths)


def _list_ignored_paths(repository_path: Path, *arguments: str) -> list[str]:
    ignored_listing = ("ls-files", "--others", "--ignored", "--no-empty-directory")
    return list_git_output_lines(repository_path, *ignored_listing, *arguments)
