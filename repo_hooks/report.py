"""What the hooks run for one event said, and where each of them ran."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


def is_edit(event: str) -> bool:
    """Whether `event` follows an edit. The other events the dispatcher gets are stops."""
    return event == "PostToolUse"


@dataclass
class Report:
    reasons: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)
    context: list[str] = field(default_factory=list)
    stop_reasons: list[str] = field(default_factory=list)
    failed: bool = False
    """A hook failed or could not run."""

    def add(self, other: Report) -> None:
        self.reasons += other.reasons
        self.messages += other.messages
        self.context += other.context
        self.stop_reasons += other.stop_reasons

    def output(self, event: str) -> dict[str, object] | None:
        """This report as the JSON a hook for `event` prints, or None when nothing was said."""
        output: dict[str, object] = {}
        if self.reasons:
            output |= {"decision": "block", "reason": "\n\n".join(self.reasons)}
        if self.messages:
            output["systemMessage"] = "\n".join(self.messages)
        if self.context:
            output["hookSpecificOutput"] = {
                "hookEventName": event,
                "additionalContext": "\n".join(self.context),
            }
        if self.stop_reasons:
            output |= {"continue": False, "stopReason": "\n".join(self.stop_reasons)}
        return output or None


@dataclass(frozen=True)
class RepoEvent:
    """One event as the repository at `directory` sees it.

    `deadline` is a `time.monotonic` value.
    """

    directory: Path
    payload: dict[str, object]
    deadline: float

    @property
    def name(self) -> str:
        return str(self.payload["hook_event_name"])

    @property
    def prefix(self) -> str:
        """What starts every message about this event."""
        return f"[{self.directory.name}] {self.name}"

    def skipped(self, why: str) -> str:
        return f"{self.prefix} hooks did not run: {why}"
