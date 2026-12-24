from pathlib import Path

from repository_audit.git import list_git_output_lines


def find_uncopied_ignored_files(repository_path: Path) -> list[str]:
    ignored = _list_untracked_matches(repository_path, "--exclude-standard")
    copied = set()
    if (repository_path / ".worktreeinclude").exists():
        copied = _list_untracked_matches(repository_path, "--exclude-from=.worktreeinclude")
    return sorted(ignored - copied)


def _list_untracked_matches(repository_path: Path, pattern_source: str) -> set[str]:
    arguments = ("ls-files", "--others", "--ignored", "--directory", pattern_source)
    return set(list_git_output_lines(repository_path, *arguments))
