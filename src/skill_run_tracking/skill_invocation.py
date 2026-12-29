from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from skill_run_tracking.skill_name import parse_skill_name


@dataclass(frozen=True)
class SkillInvocation:
    skill_name: str
    skill_args: str

    @classmethod
    def from_hook_payload(cls, payload: Mapping[str, Any]) -> "SkillInvocation":
        if "command_name" in payload:
            return cls(parse_skill_name(payload["command_name"]), payload["command_args"])
        tool_input = payload["tool_input"]
        return cls(parse_skill_name(tool_input["skill"]), tool_input.get("args", ""))
