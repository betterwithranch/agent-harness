"""Run one hook a repository declares."""

from __future__ import annotations

import json
import os
import subprocess
import time

from hook_settings import CommandHook, Rejected, not_run
from outcome import interpret
from process import execute
from report import RepoEvent, Report


def run(hook: CommandHook | Rejected, event: RepoEvent) -> Report:
    """What running `hook` for `event` said, or why it could not run."""
    if isinstance(hook, Rejected):
        return _unrun(f"{event.prefix} {hook.subject} {hook.problem}", failed=hook.failed)
    label = f"{event.prefix} {hook.name}"
    remaining = event.deadline - time.monotonic()
    if remaining <= 0:
        return _unrun(f"{label} {not_run('no time left for this event.')}")
    timeout = min(hook.timeout, remaining)
    try:
        code, stdout, stderr = execute(
            _command(hook, str(event.directory)),
            event.directory,
            _environment(str(event.directory)),
            json.dumps(event.payload | {"cwd": str(event.directory)}),
            timeout,
        )
    except (OSError, ValueError) as error:  # ValueError: a NUL character in the command
        return _unrun(f"{label} failed to start: {error}")
    except subprocess.TimeoutExpired:
        return _unrun(f"{label} timed out after {round(timeout, 1):g} seconds.")
    return interpret(event.name, label, code, stdout.strip(), stderr.strip())


def _unrun(message: str, *, failed: bool = True) -> Report:
    return Report(messages=[message], failed=failed)


def _command(hook: CommandHook, project: str) -> list[str]:
    if hook.args is None:
        return ["sh", "-c", hook.command]
    return [part.replace("${CLAUDE_PROJECT_DIR}", project) for part in (hook.command, *hook.args)]


def _environment(project: str) -> dict[str, str]:
    kept = {
        name: value
        for name, value in os.environ.items()
        if name not in ("CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA")
    }
    return kept | {"CLAUDE_PROJECT_DIR": project}
