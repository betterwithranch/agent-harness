"""How long the dispatcher has for one event, from the timeout hooks.json gives it."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

HOOKS_FILE = Path(__file__).resolve().parents[1] / "hooks" / "hooks.json"
# Left of the dispatcher's own timeout, so what has been collected is still reported.
REPORT_SECONDS = 60


class HookEntry(TypedDict, total=False):
    args: list[str]
    timeout: float


class HookGroup(TypedDict):
    hooks: list[HookEntry]


def budget_seconds(event: str) -> float:
    """How long the repository hooks of one `event` may take together."""
    return within_timeout(json.loads(HOOKS_FILE.read_text())["hooks"][event])


def within_timeout(groups: list[HookGroup]) -> float:
    """The budget that the dispatcher's entry among an event's hook groups allows."""
    timeouts = (
        hook["timeout"]
        for group in groups
        for hook in group["hooks"]
        if "timeout" in hook and any(part.endswith("/dispatch.py") for part in hook.get("args", []))
    )
    return next(timeouts) - REPORT_SECONDS
