import json
from dataclasses import dataclass
from typing import IO

import review_gate_on_sys_path  # noqa: F401
from claude_code import session_id


@dataclass(frozen=True)
class HookPayload:
    session_id: str
    command: str

    @classmethod
    def read(cls, stream: IO[str]) -> "HookPayload":
        payload = json.load(stream)
        command = payload.get("tool_input", {}).get("command", "")
        return cls(session_id(payload), command)
