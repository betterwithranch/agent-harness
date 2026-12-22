import json
from pathlib import Path

import pytest
from claude_code import BashCommand, SkillRun, gate_config, handle, parse_event
from gate import GateConfig, MissingReviews, RunCapReached

MANIFEST = json.loads(
    (Path(__file__).resolve().parents[2] / ".claude-plugin" / "plugin.json").read_text()
)


class RecordingGate:
    def __init__(self, cap=None, missing=None):
        self.cap = cap
        self.missing = missing
        self.skills = []
        self.commands = []

    def skill_started(self, skill, cwd):
        self.skills.append(skill)
        return self.cap

    def push_blocked(self, command, cwd):
        self.commands.append(command)
        return self.missing


def bash(command):
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": "/work",
    }


class TestGateConfig:
    def test_unset_options_use_the_manifest_defaults(self):
        assert gate_config(MANIFEST, {}) == GateConfig(
            max_runs=3, required_skills=("code-review", "simplify", "pr-review")
        )

    def test_set_options_override_the_defaults(self):
        environ = {
            "CLAUDE_PLUGIN_OPTION_MAX_RUNS": "5",
            "CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS": "simplify, pr-review",
        }

        assert gate_config(MANIFEST, environ) == GateConfig(
            max_runs=5, required_skills=("simplify", "pr-review")
        )

    @pytest.mark.parametrize("name", ["pr-review:pr-review", "/pr-review", "/pr-review:pr-review"])
    def test_required_skills_drop_their_slash_and_plugin_prefix(self, name):
        environ = {"CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS": name}

        assert gate_config(MANIFEST, environ).required_skills == ("pr-review",)

    def test_fractional_max_runs_is_rounded_down(self):
        environ = {"CLAUDE_PLUGIN_OPTION_MAX_RUNS": "2.5"}

        assert gate_config(MANIFEST, environ).max_runs == 2


class TestParseEvent:
    def test_skill_tool_run_names_the_skill_without_its_plugin_prefix(self):
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Skill",
            "tool_input": {"skill": "pr-review:pr-review"},
            "cwd": "/work",
        }

        assert parse_event(payload) == SkillRun("PreToolUse", "pr-review", Path("/work"))

    def test_expanded_slash_command_is_a_skill_run(self):
        payload = {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"}

        assert parse_event(payload) == SkillRun("UserPromptExpansion", "code-review", Path("."))

    def test_bash_tool_use_is_a_bash_command(self):
        assert parse_event(bash("git push")) == BashCommand("git push", Path("/work"))

    @pytest.mark.parametrize(
        "payload",
        [
            {"hook_event_name": "UserPromptSubmit", "prompt": "/code-review"},
            {"hook_event_name": "UserPromptExpansion"},
            {"hook_event_name": "PreToolUse", "tool_name": "Skill", "tool_input": {}},
            {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {}},
            {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {}},
        ],
    )
    def test_any_other_event_is_ignored(self, payload):
        assert parse_event(payload) is None


class TestHandle:
    def test_skill_run_calls_the_gate_with_the_skill(self):
        gate = RecordingGate()
        payload = {"hook_event_name": "UserPromptExpansion", "command_name": "pr-review"}

        assert handle(payload, gate) is None
        assert gate.skills == ["pr-review"]

    def test_bash_command_calls_the_gate_with_the_command(self):
        gate = RecordingGate()

        assert handle(bash("git status"), gate) is None
        assert gate.commands == ["git status"]

    def test_run_cap_becomes_additional_context_for_the_event(self):
        gate = RecordingGate(cap=RunCapReached("code-review", runs=3, max_runs=3))
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Skill",
            "tool_input": {"skill": "code-review"},
        }

        assert handle(payload, gate) == {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "additionalContext": (
                    "`code-review` has run 3 times, the cap of 3 runs. "
                    "Don't run it again. Fix what it found, or report what remains."
                ),
            }
        }

    def test_missing_reviews_become_a_denial(self):
        gate = RecordingGate(missing=MissingReviews(("pr-review",)))

        assert handle(bash("git push"), gate) == {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    "Before pushing, run /pr-review from inside the repository "
                    "and fix what they find."
                ),
            }
        }

    def test_other_events_do_not_reach_the_gate(self):
        gate = RecordingGate()

        assert handle({"hook_event_name": "Stop"}, gate) is None
        assert (gate.skills, gate.commands) == ([], [])
