"""An older git ignores the `pre-push` hook without a word, so no session may run on one."""

import json
import re
import subprocess
import sys

MINIMUM_GIT_VERSION = (2, 54)


def main() -> None:
    version_output = subprocess.run(
        ["git", "--version"], capture_output=True, text=True, check=True
    ).stdout
    major, minor = re.findall(r"\d+", version_output)[:2]
    if (int(major), int(minor)) < MINIMUM_GIT_VERSION:
        minimum_version = ".".join(map(str, MINIMUM_GIT_VERSION))
        reason = (
            f"Upgrade required: agent-harness needs git {minimum_version} or later. "
            f"Found {version_output.strip()}. Upgrade git, then start a new session."
        )
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    main()
