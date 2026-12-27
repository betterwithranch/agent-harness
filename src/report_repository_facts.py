import json
import sys
from dataclasses import asdict
from pathlib import Path

from repository_facts.find_declared_hooks import find_declared_hooks
from repository_facts.find_uncopied_ignored_paths import find_uncopied_ignored_paths
from repository_facts.git_push_hooks import probe_git_push_hooks


def main() -> int:
    repository_path = Path.cwd()
    facts = {
        "git_push_hooks": asdict(probe_git_push_hooks(repository_path)),
        "declared_hooks": find_declared_hooks(repository_path),
        "uncopied_ignored_paths": find_uncopied_ignored_paths(repository_path),
    }
    sys.stdout.write(json.dumps(facts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
