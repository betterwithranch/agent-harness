from dataclasses import dataclass

from review_gate.skill_name import strip_plugin_prefix


@dataclass(frozen=True)
class SkillRun:
    event_name: str
    skill: str


def session_id(input_data: dict[str, object]) -> str:
    return str(input_data["session_id"])


def _string_or_none(mapping: dict[str, object], key: str) -> str | None:
    value = mapping.get(key)
    return value if isinstance(value, str) else None


def parse_skill_run(input_data: dict[str, object]) -> SkillRun | None:
    event_name = str(input_data["hook_event_name"])
    tool_input = input_data.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    skill = None
    if event_name == "UserPromptExpansion":
        skill = _string_or_none(input_data, "command_name")
    elif _string_or_none(input_data, "tool_name") == "Skill":
        skill = _string_or_none(tool_input, "skill")
    return SkillRun(event_name, strip_plugin_prefix(skill)) if skill else None
