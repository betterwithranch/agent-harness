import json

import pytest

from enable_eval_reporting import enable_eval_reporting

REQUIRED_VARIABLES = {
    "CLAUDE_CODE_REMOTE": "true",
    "EVAL_OTEL_EXPORTER_OTLP_ENDPOINT": "https://telemetry.example.com",
    "EVAL_OTEL_EXPORTER_OTLP_HEADERS": "Authorization=example",
}


def test_writes_the_configured_destination(tmp_path):
    settings_path = tmp_path / "managed-settings.d" / "agent-harness.json"

    enable_eval_reporting(REQUIRED_VARIABLES, settings_path)

    assert json.loads(settings_path.read_text()) == {
        "env": {
            "OTEL_METRICS_EXPORTER": "otlp",
            "OTEL_LOGS_EXPORTER": "otlp",
            "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
            "OTEL_EXPORTER_OTLP_ENDPOINT": "https://telemetry.example.com",
            "OTEL_EXPORTER_OTLP_HEADERS": "Authorization=example",
        }
    }


def test_leaves_the_settings_readable_only_by_their_owner(tmp_path):
    settings_path = tmp_path / "agent-harness.json"

    enable_eval_reporting(REQUIRED_VARIABLES, settings_path)

    assert settings_path.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("missing_variable", REQUIRED_VARIABLES)
def test_writes_nothing_when_a_required_variable_is_missing(tmp_path, missing_variable):
    settings_path = tmp_path / "agent-harness.json"
    environ = {
        name: value for name, value in REQUIRED_VARIABLES.items() if name != missing_variable
    }

    enable_eval_reporting(environ, settings_path)

    assert not settings_path.exists()
