from pathlib import Path

from git_command import run_git


def _identify_unpushed_history(directory: Path | None) -> str:
    common_directory = ["rev-parse", "--path-format=absolute", "--git-common-dir"]
    return f"unpushed-history:{run_git(common_directory, cwd=directory)}"


def find_pushed_base(revision: str, directory: Path | None = None) -> str:
    listing = ["rev-list", "--first-parent", "--ignore-missing", revision, "--not", "--remotes"]
    unpushed = run_git(listing, cwd=directory).split()
    if not unpushed:
        return ""
    parents = run_git(["log", "-1", "--format=%P", unpushed[-1]], cwd=directory).split()
    return parents[0] if parents else _identify_unpushed_history(directory)


def find_base_of_work_in_progress(directory: Path) -> str:
    if base := find_pushed_base("HEAD", directory):
        return base
    if not run_git(["status", "--porcelain"], cwd=directory):
        return ""
    head = ["rev-list", "--max-count=1", "--ignore-missing", "HEAD"]
    return run_git(head, cwd=directory) or _identify_unpushed_history(directory)
