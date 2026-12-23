import json
import os
import re
import sys

from hook_input import session_id
from missing_skills import find_missing_skills, missing_skills_message
from plugin_options import load_plugin_options
from run_counts import RunCounts

QUOTED = re.compile(r""" "(?:\\.|[^"\\])*" | '[^']*' """, re.VERBOSE)
# `git push`, allowing global options such as `-C dir` or `-c key=value` before `push`.
PUSH_COMMAND = re.compile(r"\bgit(?:\s+-[Cc]\s+\S+|\s+-\S+)*\s+push(?![\w.-])")


def is_push_command(command: str) -> bool:
    return PUSH_COMMAND.search(QUOTED.sub('""', command)) is not None


def main() -> None:
    input_data = json.load(sys.stdin)
    # Read before the command is checked, so that an unreadable counts file blocks the command.
    run_counts = RunCounts.for_session(os.environ, session_id(input_data))
    options = load_plugin_options(os.environ)
    if not is_push_command(input_data.get("tool_input", {}).get("command", "")):
        return
    missing_skills = find_missing_skills(options.required_skills, run_counts)
    if missing_skills:
        output = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": missing_skills_message(missing_skills, options.max_runs),
        }
        sys.stdout.write(json.dumps({"hookSpecificOutput": output}))


if __name__ == "__main__":
    main()
