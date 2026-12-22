"""What a finished hook's exit code and output mean, as Claude Code reads them:
https://code.claude.com/docs/en/hooks
"""

from __future__ import annotations

import json

from report import Report

# Claude Code treats exit 2 with one of these on a stop as a missing script, not a block.
MISSING_SCRIPT = ("no such file", "can't open")
STOP_EVENTS = ("Stop", "SubagentStop")


def interpret(event: str, label: str, code: int, stdout: str, stderr: str) -> Report:
    missing_script = (
        event in STOP_EVENTS
        and not stdout
        and any(text in stderr.lower() for text in MISSING_SCRIPT)
    )
    # A SessionStart hook can't block or end the turn, which would override another hook's block.
    can_block = event != "SessionStart"
    blocked = can_block and code == 2 and not missing_script
    output = _json_object(stdout)
    succeeded = code == 0 or (output is not None and code != 2)
    report = Report(failed=not succeeded)
    if output is not None:
        specific = output.get("hookSpecificOutput")
        if isinstance(specific, dict) and (context := specific.get("additionalContext")):
            report.context.append(f"{label}: {context}")
        if message := output.get("systemMessage"):
            report.messages.append(f"{label}: {message}")
        if can_block and output.get("continue") is False:
            report.stop_reasons.append(f"{label}: {output.get('stopReason', '')}")
    if can_block and output is not None and output.get("decision") == "block":
        report.reasons.append(f"{label}: {output.get('reason', '')}")
    elif blocked:
        report.reasons.append(f"{label}:\n{stderr}")
    elif not succeeded:
        report.messages.append(f"{label} failed with exit code {code}: {stderr}")
    elif output is None and stdout and not can_block:
        report.context.append(f"{label}: {stdout}")
    return report


def _json_object(text: str) -> dict[object, object] | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None
