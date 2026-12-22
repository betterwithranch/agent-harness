"""Claude Code hook entry point: deny a push that would publish private data."""

import json
import os
import re
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

from detect import PrivateValue, kinds_in, private_values
from outgoing import outgoing_objects
from push_command import Push, Unreadable, pushes_in

SHOWN = 20
REMEDY = (
    "Remove it from every commit being pushed by rewriting those commits. Deleting it in a new "
    "commit still publishes it. Don't work around this check. If a match is a false alarm, tell "
    "the user and let them push."
)


def shown_path(path: str, values: list[PrivateValue]) -> str:
    for private in values:
        path = re.sub(re.escape(private.value), "<redacted>", path, flags=re.IGNORECASE)
    return "a file with a private value in its name" if kinds_in(path, b"", []) else path


def findings(push: Push, values: list[PrivateValue]) -> list[str]:
    found = []
    for item in outgoing_objects(push):
        for kind in kinds_in(item.path, item.content, values):
            if item.kind == "ref":
                where = "the name of a branch or tag being pushed"
            elif item.kind == "file":
                commit = f" (commit {item.revision})" if item.revision else ""
                where = f"{shown_path(item.path, values)}{commit}"
            else:
                where = f"the message of {item.kind} {item.revision[:7]}"
            found.append(f"- {kind} in {where}")
    return list(dict.fromkeys(found))


def denial_reason(command: str, directory: Path, environ: Mapping[str, str]) -> str | None:
    values = private_values(environ)
    try:
        found = [line for push in pushes_in(command, directory) for line in findings(push, values)]
    except Unreadable as unreadable:
        return str(unreadable)
    except subprocess.CalledProcessError:
        return "git couldn't list what this would send, so it can't be scanned."
    if not found:
        return None
    more = [f"- and {len(found) - SHOWN} more"] if len(found) > SHOWN else []
    return "\n".join(
        [
            "Push blocked: it would publish private data.",
            *found[:SHOWN],
            *more,
            REMEDY,
        ]
    )


def main() -> None:
    payload = json.load(sys.stdin)
    command = payload.get("tool_input", {}).get("command", "")
    reason = denial_reason(command, Path(payload["cwd"]), os.environ)
    if reason:
        output = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
        sys.stdout.write(json.dumps({"hookSpecificOutput": output}))


if __name__ == "__main__":
    main()
