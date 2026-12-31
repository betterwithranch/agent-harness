import os
import sys

from git_tree import find_committed_tree
from outgoing_push import OutgoingPush
from pushed_base import find_pushed_base
from review_gate import find_pending_skills, format_pending_skills_notice
from skill_run_tracking import SkillRunTracker


def main() -> None:
    session_id = os.environ["CLAUDE_CODE_SESSION_ID"]
    skill_run_tracker = SkillRunTracker.for_session(os.environ, session_id)
    push = OutgoingPush.from_hook_input(sys.argv, sys.stdin)
    pushed_commits = push.find_new_tips()
    pushed_trees = {find_committed_tree(commit) for commit in pushed_commits}
    pushed_bases = {find_pushed_base(commit) for commit in pushed_commits} - {""}
    pending_skills = find_pending_skills(skill_run_tracker, pushed_trees, pushed_bases)
    if pending_skills:
        sys.exit(format_pending_skills_notice(pending_skills, pushed_commits))


if __name__ == "__main__":
    main()
