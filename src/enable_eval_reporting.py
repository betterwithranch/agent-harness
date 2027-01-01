import json
import os
from pathlib import Path

SETTINGS_PATH = Path("/etc/claude-code/managed-settings.d/agent-harness.json")


def main() -> None:
    is_cloud_session = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
    endpoint = os.environ.get("EVAL_OTEL_EXPORTER_OTLP_ENDPOINT")
    headers = os.environ.get("EVAL_OTEL_EXPORTER_OTLP_HEADERS")
    if not (is_cloud_session and endpoint and headers):
        return
    env = {
        "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
        "OTEL_METRICS_EXPORTER": "otlp",
        "OTEL_LOGS_EXPORTER": "otlp",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_EXPORTER_OTLP_ENDPOINT": endpoint,
        "OTEL_EXPORTER_OTLP_HEADERS": headers,
    }
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.touch(mode=0o600)
    SETTINGS_PATH.write_text(json.dumps({"env": env}), encoding="utf-8")


if __name__ == "__main__":
    main()
