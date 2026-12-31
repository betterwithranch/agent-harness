import json
import os
import shlex
from collections.abc import Mapping
from pathlib import Path

from json_file import replace_json_file

# `claude plugin eval` drops OTEL_* variables, but its runs load managed settings.
MANAGED_SETTINGS_PATH = Path("/etc/claude-code/managed-settings.json")
STAND_INS_DIRECTORY = Path(__file__).resolve().parent.parent / "stand_ins"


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
    replace_json_file(path, settings)


def put_stand_ins_first_on_path(env_file_path: Path) -> None:
    with env_file_path.open("a", encoding="utf-8") as env_file:
        env_file.write(f'export PATH={shlex.quote(str(STAND_INS_DIRECTORY))}:"$PATH"\n')


def main() -> None:
    variables = eval_telemetry_variables(os.environ)
    if variables:
        add_to_managed_settings(MANAGED_SETTINGS_PATH, variables)
        put_stand_ins_first_on_path(Path(os.environ["CLAUDE_ENV_FILE"]))


if __name__ == "__main__":
    main()
