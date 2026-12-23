import json
from dataclasses import dataclass

from repo_hooks.json_value import JsonValue

BLOCKING_EXIT_CODE = 2


@dataclass(frozen=True)
class HookOutcome:
    block_reason: str | None = None
    message: str | None = None
    """Shown to the user, not to the agent."""
    context: str | None = None
    """Keeps the agent going without reporting a failed check."""
    stop_reason: str | None = None
    """Set when the hook ends the turn, which overrides any block."""
    succeeded: bool = True

    @classmethod
    def from_exit(cls, label: str, code: int, stdout: str, stderr: str) -> "HookOutcome":
        """Read the exit code and output as Claude Code does."""
        output = _json_object(stdout)
        said = output.get("systemMessage") if output is not None else None
        message = f"{label}: {said}" if said else None
        if output is not None and output.get("continue") is False:
            reason = f"{label}: {output.get('stopReason', '')}"
            return cls(message=message, stop_reason=reason, succeeded=False)
        if output is not None and output.get("decision") == "block":
            return cls(f"{label}: {output.get('reason', '')}", message, succeeded=False)
        if code == BLOCKING_EXIT_CODE:
            return cls(f"{label}:\n{stderr.strip()}", message, succeeded=False)
        if code != 0 and output is None:
            return cls.failure(f"{label} failed with exit code {code}: {stderr.strip()}")
        specific = output.get("hookSpecificOutput") if output is not None else None
        added = specific.get("additionalContext") if isinstance(specific, dict) else None
        return cls(message=message, context=f"{label}: {added}" if added else None)

    @classmethod
    def failure(cls, message: str) -> "HookOutcome":
        return cls(message=message, succeeded=False)

    def as_set_up(self) -> "HookOutcome":
        """A set-up hook can't block, continue or end the turn: only the user is told."""
        said = [part for part in (self.block_reason, self.message) if part]
        return HookOutcome(message="\n".join(said) or None, succeeded=self.succeeded)


def _json_object(text: str) -> dict[str, JsonValue] | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None
