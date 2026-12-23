import json
import subprocess
import sys

import count_skill_run
from run_counts import RunCounts

HOOK_COMMAND = [sys.executable, count_skill_run.__file__]
SKILL_RUN_INPUT = {
    "session_id": "a-session",
    "hook_event_name": "UserPromptExpansion",
    "command_name": "code-review",
}


def test_counts_a_required_skill_run(tmp_path, plugin_environ):
    result = subprocess.run(
        HOOK_COMMAND,
        input=json.dumps(SKILL_RUN_INPUT),
        env=plugin_environ,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
    assert RunCounts(tmp_path / "review-gate", "a-session").count_of("code-review") == 1


def test_reports_when_a_skill_reaches_the_maximum_runs(plugin_environ):
    result = subprocess.run(
        HOOK_COMMAND,
        input=json.dumps(SKILL_RUN_INPUT),
        env=plugin_environ | {"CLAUDE_PLUGIN_OPTION_MAX_RUNS": "1"},
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stderr == ""
    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptExpansion",
            "additionalContext": (
                "`code-review` has run 1 times, and the maximum is 1. "
                "Don't run it again. Fix what it found, or report what remains."
            ),
        }
    }


def test_counts_nothing_for_an_event_that_is_not_a_skill_run(tmp_path, plugin_environ):
    result = subprocess.run(
        HOOK_COMMAND,
        input=json.dumps({"session_id": "a-session", "hook_event_name": "Stop"}),
        env=plugin_environ,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
    assert list(tmp_path.iterdir()) == []


def test_counts_nothing_for_a_skill_that_is_not_required(tmp_path, plugin_environ):
    result = subprocess.run(
        HOOK_COMMAND,
        input=json.dumps(SKILL_RUN_INPUT | {"command_name": "simplify"}),
        env=plugin_environ,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
    assert list(tmp_path.iterdir()) == []
