import os
import re
import signal
import subprocess
import sys
from pathlib import Path
from typing import IO

from grader_cost import GraderCost
from telemetry_destination import TelemetryDestination

REPORT_LINE = re.compile(rb"^Report: (.+?)(?: \(kept local.*)?$", re.MULTILINE)
PUBLISHED_LINE = re.compile(rb"^Published: ", re.MULTILINE)
READ_SIZE = 65536


def relay_to_stderr(stream: IO[bytes]) -> bytes:
    output = b""
    while chunk := os.read(stream.fileno(), READ_SIZE):
        sys.stderr.buffer.write(chunk)
        sys.stderr.flush()
        output += chunk
    return output


def send_grader_cost(report_path: Path) -> None:
    grader_cost = GraderCost.from_results(report_path.with_name("aggregate-result.json"))
    destination = TelemetryDestination.from_environ(os.environ)
    if destination and grader_cost.usd:
        destination.send_metrics(grader_cost.to_otlp_metrics())


def let_interrupted_eval_report_finished_runs(process: subprocess.Popen) -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, lambda *_: process.terminate())


def main() -> int:
    process = subprocess.Popen(["claude", "plugin", "eval", *sys.argv[1:]], stderr=subprocess.PIPE)
    let_interrupted_eval_report_finished_runs(process)
    output = relay_to_stderr(process.stderr)
    report_line = REPORT_LINE.search(output)
    exit_code = process.wait()
    if report_line:
        try:
            send_grader_cost(Path(os.fsdecode(report_line[1])))
        except (OSError, KeyError, ValueError) as error:
            sys.stderr.write(f"The grader cost wasn't sent: {error!r}\n")
    elif PUBLISHED_LINE.search(output):
        sys.stderr.write("The grader cost wasn't sent: the eval didn't say where its results are\n")
    return exit_code if exit_code >= 0 else 128 - exit_code


if __name__ == "__main__":
    sys.exit(main())
