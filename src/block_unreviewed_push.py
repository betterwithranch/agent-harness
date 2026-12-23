import os
import sys

from review_gate import compose_pending_skills_notice, find_pending_skills
from skill_run_tracking import RunCountStore


def main() -> None:
    session_id = os.environ["CLAUDE_CODE_SESSION_ID"]
    run_count_tracker = RunCountStore.for_session(os.environ, session_id).read()
    pending_skills = find_pending_skills(run_count_tracker)
    if pending_skills:
        sys.exit(compose_pending_skills_notice(pending_skills))


if __name__ == "__main__":
    main()
