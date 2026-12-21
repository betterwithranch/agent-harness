"""Translate Claude Code hook payloads into gate calls, and gate results into hook output."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol

from gate import MissingReviews, RunCapReached

SLASH_COMMAND = re.compile(r"^/(?P<name>[\w:.-]+)")


class Gate(Protocol):
    def skill_ran(self, skill: str) -> RunCapReached | None: ...

    def push_blocked(self, command: str) -> MissingReviews | None: ...


@dataclass(frozen=True)
class SkillRun:
    event_name: str
    skill: str


@dataclass(frozen=True)
class BashCommand:
    command: str


def session_id(payload: dict[str, object]) -> str:
    return str(payload["session_id"])


def skill_name(raw: str) -> str:
    """Drop a plugin prefix: `pr-review:pr-review` and `pr-review` are one skill."""
    return raw.rsplit(":", 1)[-1]


def text_at(mapping: dict[str, object], key: str) -> str | None:
    value = mapping.get(key)
    return value if isinstance(value, str) else None


def parse_event(payload: dict[str, object]) -> SkillRun | BashCommand | None:
    """The one event the gate acts on, or None for any other hook event."""
    event_name = str(payload["hook_event_name"])
    tool_input = payload.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    if event_name == "UserPromptSubmit":
        prompt = text_at(payload, "prompt")
        match = prompt and SLASH_COMMAND.match(prompt.lstrip())
        return SkillRun(event_name, skill_name(match["name"])) if match else None
    tool_name = text_at(payload, "tool_name")
    skill = text_at(tool_input, "skill")
    command = text_at(tool_input, "command")
    if tool_name == "Skill" and skill:
        return SkillRun(event_name, skill_name(skill))
    if tool_name == "Bash" and command:
        return BashCommand(command)
    return None


def notice_output(event_name: str, result: RunCapReached) -> dict[str, object]:
    return {
        "hookSpecificOutput": {"hookEventName": event_name, "additionalContext": result.message}
    }


def denial_output(result: MissingReviews) -> dict[str, object]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": result.message,
        }
    }


def handle(payload: dict[str, object], gate: Gate) -> dict[str, object] | None:
    event = parse_event(payload)
    if isinstance(event, SkillRun):
        cap = gate.skill_ran(event.skill)
        return notice_output(event.event_name, cap) if cap else None
    if isinstance(event, BashCommand):
        missing = gate.push_blocked(event.command)
        return denial_output(missing) if missing else None
    return None
