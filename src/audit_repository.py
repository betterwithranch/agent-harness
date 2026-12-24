import json
import sys
from dataclasses import asdict
from pathlib import Path

from repository_audit import check_git_push_hooks, find_declared_hooks, find_uncopied_ignored_files


def main() -> int:
    repository_path = Path.cwd()
    report = {
        "git_push_hooks": asdict(check_git_push_hooks(repository_path)),
        "declared_hooks": find_declared_hooks(repository_path),
        "uncopied_ignored_files": find_uncopied_ignored_files(repository_path),
    }
    sys.stdout.write(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
