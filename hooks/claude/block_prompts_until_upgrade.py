import json
import os
import sys

from hooks.claude.hook_input import session_id
from hooks.claude.session_start_upgrade_notice import SessionStartUpgradeNotice


def main() -> None:
    message = SessionStartUpgradeNotice(os.environ, session_id(json.load(sys.stdin))).read()
    if message:
        sys.stdout.write(json.dumps({"decision": "block", "reason": message}))


if __name__ == "__main__":
    main()
