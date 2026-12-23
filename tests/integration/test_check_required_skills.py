from hook_process import HookProcess

import check_required_skills
from review_policy import REQUIRED_SKILLS
from skill_run_tracking import RunCountTracker


def test_fails_until_every_required_skill_ran(plugin_environ):
    check = HookProcess(
        check_required_skills, plugin_environ | {"CLAUDE_CODE_SESSION_ID": "a-session"}
    )

    failed_check = check.run({})

    assert failed_check.returncode == 1
    assert "Before pushing, run" in failed_check.stderr

    run_count_tracker = RunCountTracker.for_session(plugin_environ, "a-session")
    for skill_name in REQUIRED_SKILLS:
        run_count_tracker.add_run(skill_name)

    assert check.run({}).returncode == 0
