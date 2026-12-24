import json
import os
from collections.abc import Mapping
from pathlib import Path

# `claude plugin eval` drops OTEL_* variables, but its runs load managed settings.
MANAGED_SETTINGS_PATH = Path("/etc/claude-code/managed-settings.json")


def eval_telemetry_variables(environ: Mapping[str, str]) -> dict[str, str]:
    endpoint = environ.get("EVAL_OTEL_EXPORTER_OTLP_ENDPOINT")
    headers = environ.get("EVAL_OTEL_EXPORTER_OTLP_HEADERS")
    is_cloud_session = environ.get("CLAUDE_CODE_REMOTE") == "true"
    if not (is_cloud_session and endpoint and headers):
        return {}
    return {
        "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
        "OTEL_METRICS_EXPORTER": "otlp",
        "OTEL_LOGS_EXPORTER": "otlp",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_EXPORTER_OTLP_ENDPOINT": endpoint,
        "OTEL_EXPORTER_OTLP_HEADERS": headers,
    }


def add_to_managed_settings(path: Path, variables: Mapping[str, str]) -> None:
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    settings["env"] = {**settings.get("env", {}), **variables}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600)
    path.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def main() -> None:
    variables = eval_telemetry_variables(os.environ)
    if variables:
        add_to_managed_settings(MANAGED_SETTINGS_PATH, variables)


if __name__ == "__main__":
    main()
