"""A hook as a repository's settings declare it."""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from hook_outcome import HookOutcome

DEFAULT_TIMEOUT_SECONDS = 600
# Fields that change how a hook runs, so running it as a plain shell line would be wrong.
UNSUPPORTED_FIELDS = ("args", "async", "asyncRewake")


@dataclass(frozen=True)
class DeclaredHook:
    kind: str
    command: str
    timeout: float
    unsupported: tuple[str, ...]

    @classmethod
    def from_settings(
        cls, settings: dict, event: str, source: str | None = None
    ) -> list[DeclaredHook]:
        """The hooks for `event`. `source` is what a group's matcher must match, for an event
        that has matchers.
        """
        if settings.get("disableAllHooks"):
            return []
        return [
            cls(
                kind=hook.get("type", ""),
                command=hook.get("command", ""),
                timeout=float(hook.get("timeout", DEFAULT_TIMEOUT_SECONDS)),
                unsupported=tuple(field for field in UNSUPPORTED_FIELDS if hook.get(field)),
            )
            for group in settings.get("hooks", {}).get(event, [])
            if source is None or _matches(group.get("matcher"), source)
            for hook in group["hooks"]
        ]

    def run(self, label: str, directory: Path, payload: dict[str, object]) -> HookOutcome:
        if self.kind != "command" or self.unsupported:
            why = ", ".join(self.unsupported) or f"type {self.kind}"
            return HookOutcome.failure(f"{label} was not run: {why} is not supported.")
        label = f"{label} `{self.command}`"
        # Files, not pipes, so a background process the hook leaves can't hold up the result.
        with (
            tempfile.TemporaryFile("w+", errors="replace") as stdout,
            tempfile.TemporaryFile("w+", errors="replace") as stderr,
        ):
            process = subprocess.Popen(
                ["sh", "-c", self.command],
                cwd=directory,
                env=os.environ | {"CLAUDE_PROJECT_DIR": str(directory)},
                stdin=subprocess.PIPE,
                stdout=stdout,
                stderr=stderr,
                text=True,
                start_new_session=True,
            )
            try:
                process.communicate(json.dumps(payload | {"cwd": str(directory)}), self.timeout)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                return HookOutcome.failure(f"{label} timed out after {self.timeout:g} seconds.")
            stdout.seek(0)
            stderr.seek(0)
            return HookOutcome.from_exit(label, process.returncode, stdout.read(), stderr.read())


def _matches(matcher: str | None, source: str) -> bool:
    return matcher in (None, "", "*") or re.search(matcher, source) is not None
