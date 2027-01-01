import json
import subprocess

import pytest

import enable_eval_reporting

CLOUD_ENVIRON = {
    "CLAUDE_CODE_REMOTE": "true",
    "EVAL_OTEL_EXPORTER_OTLP_ENDPOINT": "https://telemetry.example.com",
    "EVAL_OTEL_EXPORTER_OTLP_HEADERS": "Authorization=example",
}


@pytest.fixture
def managed_settings_path(tmp_path, monkeypatch):
    path = tmp_path / "managed-settings.json"
    monkeypatch.setattr(enable_eval_reporting, "MANAGED_SETTINGS_PATH", path)
    return path


@pytest.fixture
def env_file_path(tmp_path, monkeypatch):
    path = tmp_path / "env.sh"
    path.write_text("export SET_BY_ANOTHER_HOOK=1\n")
    monkeypatch.setenv("CLAUDE_ENV_FILE", str(path))
    return path


@pytest.fixture(autouse=True)
def cloud_session(monkeypatch):
    for name, value in CLOUD_ENVIRON.items():
        monkeypatch.setenv(name, value)


def test_adds_the_telemetry_variables_to_managed_settings(managed_settings_path, env_file_path):
    enable_eval_reporting.main()

    variables = json.loads(managed_settings_path.read_text())["env"]
    assert variables["OTEL_EXPORTER_OTLP_ENDPOINT"] == "https://telemetry.example.com"


def test_puts_the_claude_stand_in_before_the_real_claude(managed_settings_path, env_file_path):
    enable_eval_reporting.main()

    script = f'. "{env_file_path}"; echo "$SET_BY_ANOTHER_HOOK"; command -v claude'
    output = subprocess.run(["sh", "-c", script], capture_output=True, text=True, check=True).stdout
    stand_in = enable_eval_reporting.STAND_INS_DIRECTORY / "claude"
    assert output.splitlines() == ["1", str(stand_in)]


@pytest.mark.parametrize("missing_variable", CLOUD_ENVIRON)
def test_changes_nothing_outside_a_configured_cloud_session(
    managed_settings_path, env_file_path, monkeypatch, missing_variable
):
    monkeypatch.delenv(missing_variable)

    enable_eval_reporting.main()

    assert not managed_settings_path.exists()
    assert env_file_path.read_text() == "export SET_BY_ANOTHER_HOOK=1\n"
