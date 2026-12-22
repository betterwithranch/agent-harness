import pytest
from claude_code import SkillRun, handle, parse_event
from gate import GateConfig, ReviewGate, RunCounts


class TestParseEvent:
    def test_skill_tool_run_names_the_skill_without_its_plugin_prefix(self):
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": "Skill",
            "tool_input": {"skill": "pr-review:pr-review"},
        }

        assert parse_event(payload) == SkillRun("PostToolUse", "pr-review")

    def test_expanded_slash_command_is_a_skill_run(self):
        payload = {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"}

        assert parse_event(payload) == SkillRun("UserPromptExpansion", "code-review")

    @pytest.mark.parametrize(
        "payload",
        [
            {"hook_event_name": "UserPromptSubmit", "prompt": "/code-review"},
            {"hook_event_name": "UserPromptExpansion"},
            {"hook_event_name": "PostToolUse", "tool_name": "Skill", "tool_input": {}},
            {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "x"}},
            {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {}},
        ],
    )
    def test_any_other_event_is_ignored(self, payload):
        assert parse_event(payload) is None


@pytest.fixture
def counts(tmp_path):
    return RunCounts(tmp_path, "s")


@pytest.fixture
def gate(counts):
    return ReviewGate(GateConfig(max_runs=3, required_skills=("code-review", "pr-review")), counts)


class TestHandle:
    def test_skill_run_is_counted(self, gate, counts):
        payload = {"hook_event_name": "UserPromptExpansion", "command_name": "pr-review"}

        assert handle(payload, gate) is None
        assert counts.of("pr-review") == 1

    def test_run_cap_becomes_additional_context_for_the_event(self, gate):
        gate.skill_ran("code-review")
        gate.skill_ran("code-review")
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": "Skill",
            "tool_input": {"skill": "code-review"},
        }

        assert handle(payload, gate) == {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": (
                    "`code-review` has run 3 times, the cap of 3 runs. "
                    "Don't run it again. Fix what it found, or report what remains."
                ),
            }
        }

    def test_other_events_are_not_counted(self, gate, counts):
        assert handle({"hook_event_name": "Stop"}, gate) is None
        assert counts.of("code-review") == 0
