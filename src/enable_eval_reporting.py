import json
import os
from collections.abc import Mapping
from pathlib import Path

SETTINGS_PATH = Path("/etc/claude-code/managed-settings.d/agent-harness.json")


def enable_eval_reporting(environ: Mapping[str, str], settings_path: Path) -> None:
    is_cloud_session = environ.get("CLAUDE_CODE_REMOTE") == "true"
    endpoint = environ.get("EVAL_OTEL_EXPORTER_OTLP_ENDPOINT")
    headers = environ.get("EVAL_OTEL_EXPORTER_OTLP_HEADERS")
    if not (is_cloud_session and endpoint and headers):
        return
    env = {
        "OTEL_METRICS_EXPORTER": "otlp",
        "OTEL_LOGS_EXPORTER": "otlp",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_EXPORTER_OTLP_ENDPOINT": endpoint,
        "OTEL_EXPORTER_OTLP_HEADERS": headers,
    }
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.touch(mode=0o600)
    settings_path.write_text(json.dumps({"env": env}), encoding="utf-8")


if __name__ == "__main__":
    enable_eval_reporting(os.environ, SETTINGS_PATH)
