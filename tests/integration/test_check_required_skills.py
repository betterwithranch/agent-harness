from run_hook_script import run_hook_script

import check_required_skills
from review_policy import REQUIRED_SKILLS


def test_fails_until_every_required_skill_ran(run_count_tracker, session_id, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session_id)

    failed_check = run_hook_script(check_required_skills, {})

    assert failed_check.returncode == 1
    assert "Before pushing, run" in failed_check.stderr

    for skill_name in REQUIRED_SKILLS:
        run_count_tracker.add_run(skill_name)

    assert run_hook_script(check_required_skills, {}).returncode == 0
