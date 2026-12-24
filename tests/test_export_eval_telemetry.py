import json

import pytest

from export_eval_telemetry import add_to_managed_settings, eval_telemetry_variables

CLOUD_ENVIRON = {
    "CLAUDE_CODE_REMOTE": "true",
    "EVAL_OTEL_EXPORTER_OTLP_ENDPOINT": "https://telemetry.example.com",
    "EVAL_OTEL_EXPORTER_OTLP_HEADERS": "Authorization=example",
}


def test_sends_eval_telemetry_to_the_configured_target():
    variables = eval_telemetry_variables(CLOUD_ENVIRON)

    assert variables["OTEL_EXPORTER_OTLP_ENDPOINT"] == "https://telemetry.example.com"
    assert variables["OTEL_EXPORTER_OTLP_HEADERS"] == "Authorization=example"


@pytest.mark.parametrize("missing_variable", CLOUD_ENVIRON)
def test_sets_nothing_outside_a_configured_cloud_session(missing_variable):
    environ = {name: value for name, value in CLOUD_ENVIRON.items() if name != missing_variable}

    assert eval_telemetry_variables(environ) == {}


def test_creates_managed_settings(tmp_path):
    path = tmp_path / "claude-code" / "managed-settings.json"

    add_to_managed_settings(path, {"ADDED": "1"})

    assert json.loads(path.read_text()) == {"env": {"ADDED": "1"}}


def test_leaves_managed_settings_readable_only_by_their_owner(tmp_path):
    path = tmp_path / "managed-settings.json"
    path.write_text("{}")
    path.chmod(0o644)

    add_to_managed_settings(path, {"ADDED": "1"})

    assert path.stat().st_mode & 0o777 == 0o600


def test_keeps_existing_managed_settings(tmp_path):
    path = tmp_path / "managed-settings.json"
    path.write_text(json.dumps({"model": "sonnet", "env": {"EXISTING": "1"}}))

    add_to_managed_settings(path, {"ADDED": "1"})

    assert json.loads(path.read_text()) == {
        "model": "sonnet",
        "env": {"EXISTING": "1", "ADDED": "1"},
    }
