import json
import os
import subprocess
import sys
from pathlib import Path

from git_tree import find_working_tree
from pushed_base import find_base_of_work_in_progress
from review_policy import FINDINGS_REQUIREMENT, ONCE_PER_PUSH_SKILLS, REQUIRED_SKILLS
from skill_run_tracking import SkillRunTracker, parse_skill_name

REVIEW_SCOPE_NOTICE = (
    "This run counts for the files in the checkout as they are now, so review uncommitted "
    "changes and untracked files too. Committing them doesn't need another run."
)
ONCE_PER_PUSH_NOTICE = (
    "This run counts for your unpushed work, including later changes to it. When reviewing your "
    "own work, read all of it from the local checkout, not from an open PR's head on GitHub: "
    "unpushed commits, uncommitted changes and untracked files. New work after a push needs "
    "another run. With no unpushed or uncommitted work, it counts for nothing."
)


def format_no_snapshot_notice(git_error: str) -> str:
    return (
        "This run counts for nothing, because git couldn't snapshot the working directory: "
        f"{git_error.strip()} Fix that, or `cd` into the checkout you will push, and run the "
        "skill again."
    )


def _find_coverage(skill_name: str, directory: Path) -> tuple[str, str]:
    try:
        if skill_name in ONCE_PER_PUSH_SKILLS:
            return find_base_of_work_in_progress(directory), ONCE_PER_PUSH_NOTICE
        return find_working_tree(directory), REVIEW_SCOPE_NOTICE
    except subprocess.CalledProcessError as error:
        return "", format_no_snapshot_notice(error.stderr)


def main() -> None:
    payload = json.load(sys.stdin)
    skill_reference = (
        payload["command_name"] if "command_name" in payload else payload["tool_input"]["skill"]
    )
    skill_name = parse_skill_name(skill_reference)
    if skill_name not in REQUIRED_SKILLS:
        return
    skill_run_tracker = SkillRunTracker.for_session(os.environ, payload["session_id"])
    coverage, coverage_notice = _find_coverage(skill_name, Path(payload["cwd"]))
    skill_run_tracker.add_run(skill_name, coverage)
    notices = [FINDINGS_REQUIREMENT, coverage_notice]
    hook_output = {
        "hookEventName": payload["hook_event_name"],
        "additionalContext": " ".join(notices),
    }
    sys.stdout.write(json.dumps({"hookSpecificOutput": hook_output}))


if __name__ == "__main__":
    main()
