"""What a finished hook's exit code and output mean, as Claude Code reads them:
https://code.claude.com/docs/en/hooks
"""

from __future__ import annotations

import json

from report import Report

# Claude Code treats exit 2 with one of these on a stop as a missing script, not a block.
MISSING_SCRIPT = ("no such file", "can't open")
STOP_EVENTS = ("Stop", "SubagentStop")
# The fields of a hook's JSON output that any of the events run here reads.
OUTPUT_FIELDS = frozenset(
    {
        "continue",
        "stopReason",
        "suppressOutput",
        "systemMessage",
        "decision",
        "reason",
        "hookSpecificOutput",
        "terminalSequence",
    }
)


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
    unparsed = _parse_failure(stdout) if output is None else None
    succeeded = (code == 0 and unparsed is None) or (output is not None and code != 2)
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
    elif code == 0 and unparsed:
        report.messages.append(f"{label} printed JSON that can't be parsed: {unparsed}")
    elif not succeeded:
        report.messages.append(f"{label} failed with exit code {code}: {stderr}")
    elif output is None and stdout and not can_block:
        report.context.append(f"{label}: {stdout}")
    return report


def _parse_failure(text: str) -> str | None:
    """Why stdout that reads as an attempt at JSON output isn't JSON, or None when it is
    plain text.
    """
    if not (text.startswith("{") and text.endswith("}")):
        return None
    try:
        json.loads(text)
    except ValueError as error:
        return None if _is_plain_json_lines(text) else str(error)
    return None


def _is_plain_json_lines(text: str) -> bool:
    """Whether every line is JSON on its own and none of them is a hook's output."""
    try:
        values = [json.loads(line) for line in text.splitlines() if line.strip()]
    except ValueError:
        return False
    return not any(isinstance(value, dict) and OUTPUT_FIELDS & value.keys() for value in values)


def _json_object(text: str) -> dict[object, object] | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None
