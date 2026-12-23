import json
import subprocess
import sys

from git_hook_registration import compose_git_upgrade_notice, is_git_version_below_minimum


def main() -> None:
    version_output = subprocess.run(
        ["git", "--version"], capture_output=True, text=True, check=True
    ).stdout
    if is_git_version_below_minimum(version_output):
        reason = compose_git_upgrade_notice(version_output)
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    main()
