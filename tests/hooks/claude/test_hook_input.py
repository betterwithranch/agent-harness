import pytest

from hooks.claude.hook_input import SkillRun, parse_skill_run


class TestParseSkillRun:
    def test_skill_tool_run_names_the_skill_without_its_plugin_prefix(self):
        input_data = {
            "hook_event_name": "PostToolUse",
            "tool_name": "Skill",
            "tool_input": {"skill": "pr-review:pr-review"},
        }

        assert parse_skill_run(input_data) == SkillRun("PostToolUse", "pr-review")

    def test_expanded_slash_command_is_a_skill_run(self):
        input_data = {"hook_event_name": "UserPromptExpansion", "command_name": "code-review"}

        assert parse_skill_run(input_data) == SkillRun("UserPromptExpansion", "code-review")

    @pytest.mark.parametrize(
        "input_data",
        [
            {"hook_event_name": "UserPromptSubmit", "prompt": "/code-review"},
            {"hook_event_name": "UserPromptExpansion"},
            {"hook_event_name": "PostToolUse", "tool_name": "Skill", "tool_input": {}},
            {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {}},
            {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {}},
            {"hook_event_name": "PostToolUse", "tool_name": "Read", "tool_input": {"skill": "x"}},
        ],
    )
    def test_any_other_event_is_not_a_skill_run(self, input_data):
        assert parse_skill_run(input_data) is None
