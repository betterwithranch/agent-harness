"""What a repository's hook said, read from its exit code and output as Claude Code reads them."""

from __future__ import annotations

import json
from dataclasses import dataclass

BLOCKING_EXIT_CODE = 2


@dataclass(frozen=True)
class HookOutcome:
    block_reason: str | None = None
    """Why the agent must keep working."""
    message: str | None = None
    """What to tell the user."""
    succeeded: bool = True

    @classmethod
    def from_exit(cls, label: str, code: int, stdout: str, stderr: str) -> HookOutcome:
        output = _json_object(stdout)
        said = output.get("systemMessage")
        message = f"{label}: {said}" if said else None
        if output.get("decision") == "block":
            return cls(f"{label}: {output.get('reason', '')}", message, succeeded=False)
        if code == BLOCKING_EXIT_CODE:
            return cls(f"{label}:\n{stderr.strip()}", message, succeeded=False)
        if code != 0:
            return cls.failure(f"{label} failed with exit code {code}: {stderr.strip()}")
        return cls(message=message)

    @classmethod
    def failure(cls, message: str) -> HookOutcome:
        return cls(message=message, succeeded=False)


def _json_object(text: str) -> dict[str, object]:
    try:
        value = json.loads(text)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}
