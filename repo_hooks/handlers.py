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
import tempfile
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
        if self.stop_reasons:
            output |= {"continue": False, "stopReason": "\n".join(self.stop_reasons)}
        return output or None


def matches(matcher: str | None, subject: str) -> bool:
    if matcher in (None, "", "*"):
        return True
    if EXACT_MATCHER.fullmatch(matcher):
        return subject in {part.strip() for part in re.split(r"[|,]", matcher)}
    return re.search(matcher, subject) is not None


def handlers(
    settings: dict[str, object],
    event: str,
    subject: str | None,
    repository: str,
    report: Report,
) -> list[dict]:
    """The handlers for one event. A None subject means the event takes no matcher.

    A group whose matcher Python can't read is skipped and added to `report`.
    """
    if settings.get("disableAllHooks"):
        return []
    found = []
    for group in settings.get("hooks", {}).get(event, []):
        try:
            wanted = subject is None or matches(group.get("matcher"), subject)
        except (re.error, TypeError) as error:
            report.messages.append(
                f"[{repository}] {event} matcher `{group.get('matcher')}` was skipped: {error}"
            )
            continue
        if wanted:
            found += group.get("hooks", [])
    return found


def run(
    handler: dict,
    payload: dict[str, object],
    directory: Path,
    report: Report,
    deadline: float,
) -> bool:
    """Run one handler for the repository at `directory` and add its outcome to `report`.

    False when the handler failed or could not run, and True otherwise. `deadline` is a
    `time.monotonic` value.
    """
    event = str(payload["hook_event_name"])
    if not isinstance(handler, dict):
        report.messages.append(f"[{directory.name}] {event} hook was not run: not an object.")
        return False
    label = f"[{directory.name}] {event} hook `{handler.get('command', handler.get('type'))}`"
    unsupported = [name for name in UNSUPPORTED_FIELDS if handler.get(name)]
    if handler.get("type") != "command" or unsupported:
        why = ", ".join(unsupported) or f"type {handler.get('type')}"
        report.messages.append(f"{label} was not run: {why} is not supported.")
        return True
    if problem := _malformed(handler):
        report.messages.append(f"{label} was not run: {problem}.")
        return False
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        report.messages.append(f"{label} was not run: no time left for this event.")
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
    timeout = min(handler.get("timeout", DEFAULT_TIMEOUT_SECONDS), remaining)
    try:
        code, stdout, stderr = _execute(
            command, directory, environment, json.dumps(payload | {"cwd": str(directory)}), timeout
        )
    except (OSError, ValueError) as error:  # ValueError: a NUL character in the command
        report.messages.append(f"{label} failed to start: {error}")
        return False
    except subprocess.TimeoutExpired:
        report.messages.append(f"{label} timed out after {timeout:.0f} seconds.")
        return False
    return _record(event, label, code, stdout.strip(), stderr.strip(), report)


def _malformed(handler: dict) -> str | None:
    """Why a command handler can't be run as written, or None when it can."""
    if not isinstance(handler.get("command"), str):
        return "`command` must be a string"
    args = handler.get("args", [])
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        return "`args` must be a list of strings"
    timeout = handler.get("timeout", DEFAULT_TIMEOUT_SECONDS)
    if isinstance(timeout, bool) or not isinstance(timeout, int | float) or timeout <= 0:
        return "`timeout` must be a positive number"
    return None


def _execute(
    command: list[str],
    directory: Path,
    environment: dict[str, str],
    stdin: str,
    timeout: float,
) -> tuple[int, str, str]:
    """The exit code and output of the hook's own process.

    Files rather than pipes carry its streams, so a background process it leaves running
    neither delays the result nor gets killed. That includes stdin: a pipe such a process held
    open would stall the write of a large payload. A timeout or a signal kills its process group.
    """
    with (
        tempfile.TemporaryFile() as source,
        tempfile.TemporaryFile() as output,
        tempfile.TemporaryFile() as errors,
    ):
        source.write(stdin.encode())
        source.seek(0)
        process = subprocess.Popen(
            command,
            cwd=directory,
            env=environment,
            stdin=source,
            stdout=output,
            stderr=errors,
            start_new_session=True,
        )
        try:
            code = process.wait(timeout=timeout)
        except BaseException:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            raise
        output.seek(0)
        errors.seek(0)
        return code, output.read().decode(errors="replace"), errors.read().decode(errors="replace")


def _json_object(text: str) -> dict | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _record(
    event: str,
    label: str,
    code: int,
    stdout: str,
    stderr: str,
    report: Report,
) -> bool:
    """Add one finished hook's outcome to `report`. False when Claude Code calls it a failure."""
    missing_script = (
        event in STOP_EVENTS
        and not stdout
        and any(text in stderr.lower() for text in MISSING_SCRIPT)
    )
    # A SessionStart hook can't block anything, so its exit 2 is only a failure.
    blocked = code == 2 and not missing_script and event != "SessionStart"
    output = _json_object(stdout)
    succeeded = code == 0 or (output is not None and code != 2)
    if output is not None:
        specific = output.get("hookSpecificOutput")
        if not isinstance(specific, dict):
            specific = {}
        if context := specific.get("additionalContext"):
            report.context.append(f"{label}: {context}")
        if message := output.get("systemMessage"):
            report.messages.append(f"{label}: {message}")
        if output.get("continue") is False:
            report.stop_reasons.append(f"{label}: {output.get('stopReason', '')}")
        if output.get("decision") == "block" and event != "SessionStart":
            report.reasons.append(f"{label}: {output.get('reason', '')}")
        elif blocked:
            report.reasons.append(f"{label}:\n{stderr}")
        elif code == 2:
            report.messages.append(f"{label} failed with exit code {code}: {stderr}")
    elif blocked:
        report.reasons.append(f"{label}:\n{stderr}")
    elif code != 0:
        report.messages.append(f"{label} failed with exit code {code}: {stderr}")
    elif stdout and event == "SessionStart":
        report.context.append(f"{label}: {stdout}")
    return succeeded
