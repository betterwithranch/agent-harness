"""Claude Code hook entry point: count the runs of the required skills."""

import json
import os
import sys

from claude_code import handle, session_id
from config import session_gate


def main() -> None:
    payload = json.load(sys.stdin)
    output = handle(payload, session_gate(session_id(payload), os.environ))
    if output:
        sys.stdout.write(json.dumps(output))


if __name__ == "__main__":
    main()
