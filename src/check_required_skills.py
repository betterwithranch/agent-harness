import os
import sys

from review_gate import find_pending_skills, format_pending_skills_notice
from skill_run_tracking import RunCountTracker


def main() -> None:
    session_id = os.environ["CLAUDE_CODE_SESSION_ID"]
    run_count_tracker = RunCountTracker.for_session(os.environ, session_id)
    pending_skills = find_pending_skills(run_count_tracker)
    if pending_skills:
        sys.exit(format_pending_skills_notice(pending_skills))


if __name__ == "__main__":
    main()
