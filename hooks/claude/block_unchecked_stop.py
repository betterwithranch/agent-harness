"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import sys
from pathlib import Path

from target_repository import run_checks


def main() -> None:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return
    project_directory = Path(os.environ["CLAUDE_PROJECT_DIR"])
    if failures := run_checks(project_directory, stdin=sys.stdin.read()):
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(failures)}))


if __name__ == "__main__":
    main()
