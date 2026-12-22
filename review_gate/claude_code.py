"""Translate Claude Code hook payloads into gate calls, and gate results into hook output."""

from collections.abc import Mapping
from dataclasses import dataclass

from gate import GateConfig, MissingReviews, ReviewGate, RunCapReached


@dataclass(frozen=True)
class SkillRun:
    event_name: str
    skill: str


@dataclass(frozen=True)
class BashCommand:
    command: str


def gate_config(manifest: dict[str, dict], environ: Mapping[str, str]) -> GateConfig:
    # Claude Code exports only the options the user has set, so defaults come from the manifest.
    options = manifest["userConfig"]
    max_runs = environ.get("CLAUDE_PLUGIN_OPTION_MAX_RUNS", options["max_runs"]["default"])
    # A list option is exported as one comma-separated string.
    skills = environ.get("CLAUDE_PLUGIN_OPTION_REQUIRED_SKILLS")
    required_skills = (
        options["required_skills"]["default"]
        if skills is None
        else [
            skill_name(name.strip().removeprefix("/")) for name in skills.split(",") if name.strip()
        ]
    )
    return GateConfig(max_runs=int(float(max_runs)), required_skills=tuple(required_skills))


def session_id(payload: dict[str, object]) -> str:
    return str(payload["session_id"])


def skill_name(raw: str) -> str:
    """Drop a plugin prefix: `pr-review:pr-review` and `pr-review` are one skill."""
    return raw.rsplit(":", 1)[-1]


def text_at(mapping: dict[str, object], key: str) -> str | None:
    value = mapping.get(key)
    return value if isinstance(value, str) else None


def parse_event(payload: dict[str, object]) -> SkillRun | BashCommand | None:
    event_name = str(payload["hook_event_name"])
    tool_input = payload.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    if event_name == "UserPromptExpansion":
        command_name = text_at(payload, "command_name")
        return SkillRun(event_name, skill_name(command_name)) if command_name else None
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


def handle(payload: dict[str, object], gate: ReviewGate) -> dict[str, object] | None:
    event = parse_event(payload)
    if isinstance(event, SkillRun):
        cap = gate.skill_ran(event.skill)
        return notice_output(event.event_name, cap) if cap else None
    if isinstance(event, BashCommand):
        missing = gate.push_blocked(event.command)
        return denial_output(missing) if missing else None
    return None
