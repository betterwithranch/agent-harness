import json
import os
import sys

from review_policy import (
    FINDINGS_REQUIREMENT,
    REQUIRED_SKILLS,
    format_run_cap_notice,
    is_effort_too_low,
    is_run_cap_reached,
)
from skill_run_tracking import RunCountTracker, SkillInvocation


def main() -> None:
    payload = json.load(sys.stdin)
    invocation = SkillInvocation.from_hook_payload(payload)
    skill_name = invocation.skill_name
    if skill_name not in REQUIRED_SKILLS or is_effort_too_low(skill_name, invocation.skill_args):
        return
    run_count_tracker = RunCountTracker.for_session(os.environ, payload["session_id"])
    run_count = run_count_tracker.add_run(skill_name)
    notices = [FINDINGS_REQUIREMENT]
    if is_run_cap_reached(run_count):
        notices.append(format_run_cap_notice(skill_name, run_count))
    hook_output = {
        "hookEventName": payload["hook_event_name"],
        "additionalContext": " ".join(notices),
    }
    sys.stdout.write(json.dumps({"hookSpecificOutput": hook_output}))


if __name__ == "__main__":
    main()
