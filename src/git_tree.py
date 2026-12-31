import os
import shutil
import tempfile
from pathlib import Path

from git_command import run_git


def find_working_tree(directory: Path) -> str:
    index_path = ["rev-parse", "--path-format=absolute", "--git-path", "index"]
    index = Path(run_git(index_path, cwd=directory))
    with tempfile.TemporaryDirectory() as temporary_directory:
        temporary_index = Path(temporary_directory) / "index"
        if index.exists():
            # copy2 keeps the modification time, which git compares to spot changed files.
            shutil.copy2(index, temporary_index)
        environment = {**os.environ, "GIT_INDEX_FILE": str(temporary_index)}
        run_git(["add", "--all"], cwd=directory, env=environment)
        return run_git(["write-tree"], cwd=directory, env=environment)


def find_committed_tree(commit: str) -> str:
    return run_git(["rev-parse", f"{commit}^{{tree}}"])
