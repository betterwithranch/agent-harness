import json
import os
import re
import sys

from hooks.claude.hook_input import session_id
from review_gate.missing_skills import find_missing_skills, missing_skills_message
from review_gate.plugin_options import load_plugin_options
from review_gate.run_counts import RunCounts

QUOTED = re.compile(r""" "(?:\\.|[^"\\])*" | '[^']*' """, re.VERBOSE)
PUSH_COMMAND = re.compile(r"\bgit(?:\s+-[Cc]\s+\S+|\s+-\S+)*\s+push(?![\w.-])")


def is_push_command(command: str) -> bool:
    return PUSH_COMMAND.search(QUOTED.sub('""', command)) is not None


def _bash_command(input_data: dict[str, object]) -> str | None:
    tool_input = input_data.get("tool_input")
    if input_data.get("tool_name") != "Bash" or not isinstance(tool_input, dict):
        return None
    command = tool_input.get("command")
    return command if isinstance(command, str) else None


def main() -> None:
    input_data = json.load(sys.stdin)
    # Read before the command is checked, so that an unreadable counts file blocks the command.
    run_counts = RunCounts.for_session(os.environ, session_id(input_data))
    options = load_plugin_options(os.environ)
    command = _bash_command(input_data)
    if command is None or not is_push_command(command):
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
