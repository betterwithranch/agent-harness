import pytest

import check_required_skills
from review_gate import format_pending_skills_notice
from review_policy import REQUIRED_SKILLS


@pytest.fixture(autouse=True)
def claude_code_session(session_id, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session_id)


def test_fails_and_names_the_pending_skills(plugin_data_directory, run_hook_script):
    result = run_hook_script(check_required_skills, {})

    assert result.returncode == 1
    assert result.stderr == f"{format_pending_skills_notice(REQUIRED_SKILLS)}\n"


def test_passes_after_every_required_skill_ran(run_count_tracker, run_hook_script):
    for skill_name in REQUIRED_SKILLS:
        run_count_tracker.add_run(skill_name)

    assert run_hook_script(check_required_skills, {}).returncode == 0
