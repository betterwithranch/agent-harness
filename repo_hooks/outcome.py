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
    # A SessionStart hook can't block anything, so its exit 2 is only a failure.
    blocked = code == 2 and not missing_script and event != "SessionStart"
    output = _json_object(stdout)
    succeeded = code == 0 or (output is not None and code != 2)
    report = Report(failed=not succeeded)
    if output is not None:
        specific = output.get("hookSpecificOutput")
        if isinstance(specific, dict) and (context := specific.get("additionalContext")):
            report.context.append(f"{label}: {context}")
        if message := output.get("systemMessage"):
            report.messages.append(f"{label}: {message}")
        # Nor can a SessionStart hook end the turn: that would override another hook's block.
        if output.get("continue") is False and event != "SessionStart":
            report.stop_reasons.append(f"{label}: {output.get('stopReason', '')}")
    if output is not None and output.get("decision") == "block" and event != "SessionStart":
        report.reasons.append(f"{label}: {output.get('reason', '')}")
    elif blocked:
        report.reasons.append(f"{label}:\n{stderr}")
    elif not succeeded:
        report.messages.append(f"{label} failed with exit code {code}: {stderr}")
    elif output is None and stdout and event == "SessionStart":
        report.context.append(f"{label}: {stdout}")
    return report


def _json_object(text: str) -> dict | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None
