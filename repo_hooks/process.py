"""Run a command without letting what it leaves behind delay the result."""

from __future__ import annotations

import os
import signal
import subprocess
import tempfile
from pathlib import Path


def execute(
    command: list[str],
    directory: Path,
    environment: dict[str, str],
    stdin: str,
    timeout: float,
) -> tuple[int, str, str]:
    """The exit code and output of the command's own process.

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
