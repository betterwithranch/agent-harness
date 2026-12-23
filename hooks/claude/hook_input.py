from dataclasses import dataclass

from repo_hooks import JsonValue


@dataclass(frozen=True)
class HookInput:
    session_id: str
    payload: dict[str, JsonValue]
    """Passed on whole to the repositories' hooks."""

    @classmethod
    def from_payload(cls, payload: JsonValue) -> "HookInput":
        if not isinstance(payload, dict):
            raise TypeError("A hook payload must be a JSON object.")
        return cls(str(payload["session_id"]), payload)
