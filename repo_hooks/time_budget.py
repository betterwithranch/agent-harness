"""How long the dispatcher has for one event, from the timeout hooks.json gives it."""

from __future__ import annotations

import json
from pathlib import Path

HOOKS_FILE = Path(__file__).resolve().parents[1] / "hooks" / "hooks.json"
# Left of the dispatcher's own timeout, so what has been collected is still reported.
REPORT_SECONDS = 60


def budget_seconds(event: str) -> float:
    """How long the repository hooks of one `event` may take together."""
    groups = json.loads(HOOKS_FILE.read_text())["hooks"][event]
    timeouts = (
        hook["timeout"]
        for group in groups
        for hook in group["hooks"]
        if any(argument.endswith("/dispatch.py") for argument in hook.get("args", []))
    )
    return next(timeouts) - REPORT_SECONDS
