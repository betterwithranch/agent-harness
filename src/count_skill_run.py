import json
import os
import sys

from review_gate import (
    REQUIRED_SKILLS,
    RunCountsFile,
    Skill,
    compose_run_cap_notice,
    is_run_cap_reached,
)


def main() -> None:
    payload = json.load(sys.stdin)
    # Read first, so that an unreadable counts file fails on every event.
    run_counts_file = RunCountsFile.for_session(os.environ, payload["session_id"])
    run_count_tracker = run_counts_file.read()
    reference = (
        payload["command_name"] if "command_name" in payload else payload["tool_input"]["skill"]
    )
    skill = Skill.from_reference(reference).name
    if skill not in REQUIRED_SKILLS:
        return
    runs = run_count_tracker.add_run(skill)
    run_counts_file.write(run_count_tracker)
    if is_run_cap_reached(runs):
        output = {
            "hookEventName": payload["hook_event_name"],
            "additionalContext": compose_run_cap_notice(skill, runs),
        }
        sys.stdout.write(json.dumps({"hookSpecificOutput": output}))


if __name__ == "__main__":
    main()
