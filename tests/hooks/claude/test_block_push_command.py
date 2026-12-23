import json
import subprocess

import pytest

from hooks.claude import block_push_command
from hooks.claude.block_push_command import is_push_command
from review_gate.missing_skills import missing_skills_message
from review_gate.run_counts import RunCounts


@pytest.fixture
def run_hook(module_command):
    def run(command, environ):
        input_data = {
            "session_id": "a-session",
            "tool_name": "Bash",
            "tool_input": {"command": command},
        }
        return subprocess.run(
            module_command(block_push_command),
            input=json.dumps(input_data),
            env=environ,
            capture_output=True,
            text=True,
            check=False,
        )

    return run


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git -C repo push origin HEAD",
        'git -C "my repo" push',
        "git -c core.x=1 push",
        "git --no-pager push",
        "cd x && git push --force-with-lease",
    ],
)
def test_a_git_push_is_a_push_command(command):
    assert is_push_command(command) is True


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        'git commit -m "explain the git push gate"',
        "git log --grep push",
        "git -c push.default=current status",
    ],
)
def test_other_commands_are_not_push_commands(command):
    assert is_push_command(command) is False


def test_denies_an_unreviewed_push(run_hook, plugin_environ):
    result = run_hook("git push", plugin_environ)

    assert result.returncode == 0
    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": missing_skills_message(("code-review", "pr-review"), 3),
        }
    }


def test_allows_a_push_after_every_required_skill_ran(run_hook, plugin_environ):
    run_counts = RunCounts.for_session(plugin_environ, "a-session")
    run_counts.increment("code-review")
    run_counts.increment("pr-review")

    result = run_hook("git push", plugin_environ)

    assert result.returncode == 0
    assert result.stdout == ""


def test_allows_a_command_that_does_not_push(run_hook, plugin_environ):
    result = run_hook("git status", plugin_environ)

    assert result.returncode == 0
    assert result.stdout == ""
