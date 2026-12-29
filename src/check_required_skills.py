import os
import sys

from outgoing_push import OutgoingPush
from review_gate import find_pending_skills, format_pending_skills_notice
from skill_run_tracking import SkillRunTracker


def main() -> None:
    session_id = os.environ["CLAUDE_CODE_SESSION_ID"]
    skill_run_tracker = SkillRunTracker.for_session(os.environ, session_id)
    push = OutgoingPush.from_hook_input(sys.argv, sys.stdin)
    pending_skills = find_pending_skills(skill_run_tracker, push.find_pushed_commits())
    if pending_skills:
        sys.exit(format_pending_skills_notice(pending_skills))


if __name__ == "__main__":
    main()
