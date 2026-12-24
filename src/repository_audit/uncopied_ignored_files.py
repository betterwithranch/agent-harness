from pathlib import Path

from repository_audit.git import list_git_output_lines


def find_uncopied_ignored_files(repository_path: Path) -> list[str]:
    ignored = _list_ignored(repository_path, "--exclude-standard", "--directory")
    copied = set()
    if (repository_path / ".worktreeinclude").exists():
        copied = set(_list_ignored(repository_path, "--exclude-from=.worktreeinclude"))
    uncopied = []
    for entry in ignored:
        if entry.endswith("/") and any(path.startswith(entry) for path in copied):
            uncopied += _list_ignored(repository_path, "--exclude-standard", "--", entry)
        else:
            uncopied.append(entry)
    return sorted(set(uncopied) - copied)


def _list_ignored(repository_path: Path, *arguments: str) -> list[str]:
    command = ("ls-files", "--others", "--ignored", "--no-empty-directory")
    return list_git_output_lines(repository_path, *command, *arguments)
