import json
import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from enable_eval_reporting import STAND_INS_DIRECTORY


@pytest.fixture
def received_requests():
    return []


@pytest.fixture
def telemetry_endpoint(received_requests):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            received_requests.append((self.path, self.headers["Authorization"], body))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


@pytest.fixture
def results_directory(tmp_path):
    directory = tmp_path / "eval results"
    directory.mkdir()
    results = {
        "suite": {"judgeModel": "a-model"},
        "cases": [{"arms": {"with": [{"judgeCostUsd": 0.25}]}}],
    }
    (directory / "aggregate-result.json").write_text(json.dumps(results))
    return directory


@pytest.fixture
def run_claude(tmp_path, results_directory, telemetry_endpoint):
    def run(*arguments, endpoint=telemetry_endpoint, last_line=None):
        last_line = last_line or f"Report: {results_directory}/report.html"
        real_directory = tmp_path / "real"
        real_directory.mkdir()
        real_claude = real_directory / "claude"
        real_claude.write_text(f'#!/bin/sh\necho "real $*"\necho "{last_line}" >&2\nexit 3\n')
        real_claude.chmod(0o755)
        environ = {
            **os.environ,
            "PATH": os.pathsep.join(
                [str(STAND_INS_DIRECTORY), str(real_directory), os.environ["PATH"]]
            ),
            "no_proxy": "127.0.0.1",
            "EVAL_OTEL_EXPORTER_OTLP_ENDPOINT": endpoint,
            "EVAL_OTEL_EXPORTER_OTLP_HEADERS": "Authorization=Bearer%20example",
        }
        return subprocess.run(
            ["claude", *arguments], env=environ, capture_output=True, text=True, check=False
        )

    return run


def test_sends_the_grader_cost_of_an_eval(run_claude, received_requests):
    run_claude("plugin", "eval", "./a-plugin")

    [(path, authorization, body)] = received_requests
    [metric] = body["resourceMetrics"][0]["scopeMetrics"][0]["metrics"]
    [data_point] = metric["sum"]["dataPoints"]
    assert path == "/v1/metrics"
    assert authorization == "Bearer example"
    assert metric["name"] == "claude_code.cost.usage"
    assert data_point["asDouble"] == 0.25


def test_sends_the_grader_cost_of_an_eval_whose_report_was_kept_local(
    run_claude, received_requests, results_directory
):
    run_claude(
        "plugin",
        "eval",
        last_line=f"Report: {results_directory}/report.html (kept local: this run appears to have"
        " been started by a Claude Code session rather than a person)",
    )

    assert len(received_requests) == 1


def test_says_when_a_published_eval_does_not_name_its_results(run_claude, received_requests):
    result = run_claude("plugin", "eval", last_line="Published: https://example.com/report")

    assert "The grader cost wasn't sent" in result.stderr
    assert received_requests == []


def test_an_eval_behaves_as_the_real_command_does(run_claude, results_directory):
    result = run_claude("plugin", "eval", "./a plugin", "--runs", "1")

    assert result.stdout == "real plugin eval ./a plugin --runs 1\n"
    assert result.stderr == f"Report: {results_directory}/report.html\n"
    assert result.returncode == 3


def test_an_eval_keeps_its_exit_code_when_the_grader_cost_cannot_be_sent(run_claude):
    result = run_claude("plugin", "eval", endpoint="http://127.0.0.1:1")

    assert "The grader cost wasn't sent" in result.stderr
    assert result.returncode == 3


@pytest.mark.parametrize("arguments", [("-p", "plugin eval"), ("plugin", "eval", "init"), ()])
def test_passes_other_commands_to_the_real_claude(run_claude, received_requests, arguments):
    result = run_claude(*arguments)

    assert result.stdout == f"real {' '.join(arguments)}\n"
    assert received_requests == []
