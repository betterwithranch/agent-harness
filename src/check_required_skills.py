import os
import sys

from review_gate import find_pending_skills, format_pending_skills_notice
from skill_run_tracking import RunCountTracker
from skill_run_tracking.run_count_store import SESSION_ID_VARIABLE


def main() -> None:
    session_id = os.environ[SESSION_ID_VARIABLE]
    run_count_tracker = RunCountTracker.for_session(os.environ, session_id)
    pending_skills = find_pending_skills(run_count_tracker)
    if pending_skills:
        sys.exit(format_pending_skills_notice(pending_skills))


if __name__ == "__main__":
    main()
