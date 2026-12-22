"""Translate Claude Code hook payloads into gate calls, and gate results into hook output."""

from collections.abc import Mapping
from dataclasses import dataclass

from config import skill_name
from gate import ReviewGate, RunCapReached


@dataclass(frozen=True)
class SkillRun:
    event_name: str
    skill: str


def session_id(payload: Mapping[str, object]) -> str:
    return str(payload["session_id"])


def text_at(mapping: Mapping[str, object], key: str) -> str | None:
    value = mapping.get(key)
    return value if isinstance(value, str) else None


def parse_event(payload: Mapping[str, object]) -> SkillRun | None:
    event_name = str(payload["hook_event_name"])
    tool_input = payload.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    if event_name == "UserPromptExpansion":
        command_name = text_at(payload, "command_name")
        return SkillRun(event_name, skill_name(command_name)) if command_name else None
    tool_name = text_at(payload, "tool_name")
    skill = text_at(tool_input, "skill")
    if tool_name == "Skill" and skill:
        return SkillRun(event_name, skill_name(skill))
    return None


def notice_output(event_name: str, result: RunCapReached) -> dict[str, object]:
    return {
        "hookSpecificOutput": {"hookEventName": event_name, "additionalContext": result.message}
    }


def handle(payload: Mapping[str, object], gate: ReviewGate) -> dict[str, object] | None:
    event = parse_event(payload)
    if not event:
        return None
    cap = gate.skill_ran(event.skill)
    return notice_output(event.event_name, cap) if cap else None
