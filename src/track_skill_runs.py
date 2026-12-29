import json
import os
import sys
from pathlib import Path

from checked_out_commit import find_checked_out_commit
from review_policy import (
    FINDINGS_REQUIREMENT,
    REQUIRED_SKILLS,
    format_run_cap_notice,
    is_run_cap_reached,
)
from skill_run_tracking import SkillRunTracker, parse_skill_name

NO_COMMIT_NOTICE = (
    "This run counts for no commit, because the working directory has none checked out. "
    "`cd` into the checkout you will push before running the skill."
)


def main() -> None:
    payload = json.load(sys.stdin)
    skill_reference = (
        payload["command_name"] if "command_name" in payload else payload["tool_input"]["skill"]
    )
    skill_name = parse_skill_name(skill_reference)
    if skill_name not in REQUIRED_SKILLS:
        return
    skill_run_tracker = SkillRunTracker.for_session(os.environ, payload["session_id"])
    checked_out_commit = find_checked_out_commit(Path(payload["cwd"]))
    run_count = skill_run_tracker.add_run(skill_name, checked_out_commit)
    notices = [FINDINGS_REQUIREMENT]
    if not checked_out_commit:
        notices.append(NO_COMMIT_NOTICE)
    if is_run_cap_reached(run_count):
        notices.append(format_run_cap_notice(skill_name, run_count))
    hook_output = {
        "hookEventName": payload["hook_event_name"],
        "additionalContext": " ".join(notices),
    }
    sys.stdout.write(json.dumps({"hookSpecificOutput": hook_output}))


if __name__ == "__main__":
    main()
