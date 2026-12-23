import json
import sys

from review_gate.git import Git


def main() -> None:
    git = Git()
    if not git.supports_config_hooks:
        sys.stdout.write(json.dumps({"decision": "block", "reason": git.upgrade_required_message}))


if __name__ == "__main__":
    main()
