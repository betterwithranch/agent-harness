"""A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`."""

import json
import os
import sys
from pathlib import Path

from target_repository import Hooks, Repository


def main() -> None:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return
    payload = sys.stdin.read()
    project_directory = Path(os.environ["CLAUDE_PROJECT_DIR"])
    block_reasons = []
    for repository in Repository.all_in(project_directory):
        hooks = Hooks.from_repository(repository)
        if not hooks.stop:
            continue
        for hook in hooks.session_start:
            hook.run(repository, payload)
        for hook in hooks.stop:
            if block_reason := hook.run(repository, payload).block_reason:
                block_reasons.append(f"[{repository.path}] `{hook.command}`:\n{block_reason}")
    if block_reasons:
        sys.stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(block_reasons)}))


if __name__ == "__main__":
    main()
