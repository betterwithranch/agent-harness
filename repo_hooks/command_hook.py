import json
import os
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from repo_hooks.hook_outcome import HookOutcome
from repo_hooks.json_value import JsonValue

DEFAULT_TIMEOUT_SECONDS = 600.0
PLUGIN_VARIABLES = ("CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA")


@dataclass(frozen=True)
class CommandHook:
    command: str
    timeout: float = DEFAULT_TIMEOUT_SECONDS
    rejection: str | None = None
    """Why the hook can't run."""

    def run(
        self, label: str, directory: Path, payload: dict[str, JsonValue], deadline: float
    ) -> HookOutcome:
        """`deadline` is a `time.monotonic` value that no hook may run past."""
        if self.rejection:
            return HookOutcome.failure(f"{label}: {self.rejection}")
        label = f"{label} `{self.command}`"
        timeout = min(self.timeout, deadline - time.monotonic())
        if timeout <= 0:
            return HookOutcome.failure(f"{label} was not run: no time left.")
        try:
            code, stdout, stderr = self._execute(directory, json.dumps(payload), timeout)
        except subprocess.TimeoutExpired:
            return HookOutcome.failure(f"{label} timed out after {timeout:g} seconds.")
        except (OSError, ValueError) as error:  # ValueError: a NUL character in the command
            return HookOutcome.failure(f"{label} failed to start: {error}")
        return HookOutcome.from_exit(label, code, stdout, stderr)

    def _execute(self, directory: Path, stdin: str, timeout: float) -> tuple[int, str, str]:
        environment = {k: v for k, v in os.environ.items() if k not in PLUGIN_VARIABLES}
        # Files, not pipes: a background process the hook leaves can't hold up the result, and
        # one holding stdin open can't stall the write of a large payload.
        with (
            tempfile.TemporaryFile("w+") as source,
            tempfile.TemporaryFile("w+", errors="replace") as output,
            tempfile.TemporaryFile("w+", errors="replace") as errors,
        ):
            source.write(stdin)
            source.seek(0)
            process = subprocess.Popen(
                ["sh", "-c", self.command],
                cwd=directory,
                env=environment | {"CLAUDE_PROJECT_DIR": str(directory)},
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
            return code, output.read(), errors.read()
