import json

import pytest

import enable_eval_reporting

CLOUD_ENVIRON = {
    "CLAUDE_CODE_REMOTE": "true",
    "EVAL_OTEL_EXPORTER_OTLP_ENDPOINT": "https://telemetry.example.com",
    "EVAL_OTEL_EXPORTER_OTLP_HEADERS": "Authorization=example",
}


@pytest.fixture
def settings_path(tmp_path, monkeypatch):
    path = tmp_path / "managed-settings.d" / "agent-harness.json"
    monkeypatch.setattr(enable_eval_reporting, "SETTINGS_PATH", path)
    return path


@pytest.fixture(autouse=True)
def cloud_session(monkeypatch):
    for name, value in CLOUD_ENVIRON.items():
        monkeypatch.setenv(name, value)


def test_points_claude_code_at_the_configured_destination(settings_path):
    enable_eval_reporting.main()

    env = json.loads(settings_path.read_text())["env"]
    assert env["OTEL_EXPORTER_OTLP_ENDPOINT"] == "https://telemetry.example.com"
    assert env["OTEL_EXPORTER_OTLP_HEADERS"] == "Authorization=example"


def test_leaves_the_settings_readable_only_by_their_owner(settings_path):
    enable_eval_reporting.main()

    assert settings_path.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("missing_variable", CLOUD_ENVIRON)
def test_writes_nothing_outside_a_configured_cloud_session(
    settings_path, monkeypatch, missing_variable
):
    monkeypatch.delenv(missing_variable)

    enable_eval_reporting.main()

    assert not settings_path.exists()
