"""Run the command hooks a repository's settings declare, and combine what they say.

Follows how Claude Code reads hook matchers, exit codes and JSON output:
https://code.claude.com/docs/en/hooks
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_TIMEOUT_SECONDS = 600
EXACT_MATCHER = re.compile(r"[A-Za-z0-9_\- ,|]*")
UNSUPPORTED_FIELDS = ("if", "async", "asyncRewake")
# Claude Code treats exit 2 with one of these on a stop as a missing script, not a block.
MISSING_SCRIPT = ("no such file", "can't open")
STOP_EVENTS = ("Stop", "SubagentStop")


@dataclass
class Report:
    """What every hook run for one event said."""

    reasons: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)
    context: list[str] = field(default_factory=list)
    stop_reasons: list[str] = field(default_factory=list)
    halt: bool = False

    def output(self, event: str) -> dict[str, object] | None:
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
        if self.halt:
            output |= {"continue": False, "stopReason": "\n".join(self.stop_reasons)}
        return output or None


def matches(matcher: str | None, subject: str) -> bool:
    if matcher in (None, "", "*"):
        return True
    if EXACT_MATCHER.fullmatch(matcher):
        return subject in {part.strip() for part in re.split(r"[|,]", matcher)}
    return re.search(matcher, subject) is not None


def handlers(settings: dict[str, object], event: str, subject: str | None) -> list[dict]:
    """The handlers for one event. A None subject means the event takes no matcher."""
    if settings.get("disableAllHooks"):
        return []
    return [
        handler
        for group in settings.get("hooks", {}).get(event, [])
        if subject is None or matches(group.get("matcher"), subject)
        for handler in group.get("hooks", [])
    ]


def run(
    handler: dict,
    payload: dict[str, object],
    directory: Path,
    report: Report,
    deadline: float,
) -> bool:
    """Run one handler for the repository at `directory` and add its outcome to `report`.

    True when the handler ran and exited 0. `deadline` is a `time.monotonic` value.
    """
    event = str(payload["hook_event_name"])
    label = f"[{directory.name}] {event} hook `{handler.get('command', handler.get('type'))}`"
    unsupported = [name for name in UNSUPPORTED_FIELDS if name in handler]
    if handler.get("type") != "command" or unsupported:
        why = ", ".join(unsupported) or f"type {handler.get('type')}"
        report.messages.append(f"{label} was not run: {why} is not supported.")
        return True
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        _failed(handler, f"{label} was not run: no time left for this event.", report)
        return False

    def expand(text: str) -> str:
        return text.replace("${CLAUDE_PROJECT_DIR}", str(directory))

    if "args" in handler:
        command = [expand(handler["command"]), *map(expand, handler["args"])]
    else:
        command = ["sh", "-c", handler["command"]]
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in ("CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA")
    }
    environment["CLAUDE_PROJECT_DIR"] = str(directory)
    try:
        process = subprocess.Popen(
            command,
            cwd=directory,
            env=environment,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
            start_new_session=True,
        )
    except OSError as error:
        _failed(handler, f"{label} failed to start: {error}", report)
        return False
    timeout = min(handler.get("timeout", DEFAULT_TIMEOUT_SECONDS), remaining)
    try:
        stdout, stderr = process.communicate(
            json.dumps(payload | {"cwd": str(directory)}), timeout=timeout
        )
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        _failed(handler, f"{label} timed out after {timeout:.0f} seconds.", report)
        return False
    _record(handler, event, label, process.returncode, stdout.strip(), stderr.strip(), report)
    return process.returncode == 0


def _failed(handler: dict, message: str, report: Report) -> None:
    target = report.reasons if handler.get("onFailure") == "block" else report.messages
    target.append(message)


def _json_object(text: str) -> dict | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _record(
    handler: dict,
    event: str,
    label: str,
    code: int,
    stdout: str,
    stderr: str,
    report: Report,
) -> None:
    missing_script = (
        event in STOP_EVENTS
        and not stdout
        and any(text in stderr.lower() for text in MISSING_SCRIPT)
    )
    # A SessionStart hook can't block anything, so its exit 2 is only a failure.
    blocked = code == 2 and not missing_script and event != "SessionStart"
    output = _json_object(stdout)
    if output is not None:
        specific = output.get("hookSpecificOutput") or {}
        if context := specific.get("additionalContext"):
            report.context.append(f"{label}: {context}")
        if message := output.get("systemMessage"):
            report.messages.append(f"{label}: {message}")
        if output.get("continue") is False:
            report.halt = True
            report.stop_reasons.append(f"{label}: {output.get('stopReason', '')}")
        if output.get("decision") == "block":
            report.reasons.append(f"{label}: {output.get('reason', '')}")
        elif blocked:
            report.reasons.append(f"{label}:\n{stderr}")
    elif blocked:
        report.reasons.append(f"{label}:\n{stderr}")
    elif code != 0:
        _failed(handler, f"{label} failed with exit code {code}: {stderr}", report)
    elif stdout and event == "SessionStart":
        report.context.append(f"{label}: {stdout}")
