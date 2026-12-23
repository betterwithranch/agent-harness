import json
import os
import sys

from review_policy import REQUIRED_SKILLS, compose_run_cap_notice, is_run_cap_reached
from skill_run_tracking import RunCountStore, parse_skill_name


def main() -> None:
    payload = json.load(sys.stdin)
    # Read first, so that an unreadable counts file fails on every event.
    run_count_store = RunCountStore.for_session(os.environ, payload["session_id"])
    run_count_tracker = run_count_store.read()
    skill_reference = (
        payload["command_name"] if "command_name" in payload else payload["tool_input"]["skill"]
    )
    skill_name = parse_skill_name(skill_reference)
    if skill_name not in REQUIRED_SKILLS:
        return
    run_count = run_count_tracker.add_run(skill_name)
    run_count_store.write(run_count_tracker)
    if is_run_cap_reached(run_count):
        hook_output = {
            "hookEventName": payload["hook_event_name"],
            "additionalContext": compose_run_cap_notice(skill_name, run_count),
        }
        sys.stdout.write(json.dumps({"hookSpecificOutput": hook_output}))


if __name__ == "__main__":
    main()
