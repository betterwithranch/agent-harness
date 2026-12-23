import os
import shutil
import subprocess


def _read_from_github(
    endpoint: str, jq_filter: str, environment: dict[str, str] | None = None
) -> str:
    if not shutil.which("gh"):
        return ""
    command = ["gh", "api", endpoint, "--jq", jq_filter]
    result = subprocess.run(command, env=environment, capture_output=True, text=True, check=False)
    request_failed = result.returncode != 0
    value_or_error_message = result.stdout.strip()
    return "" if request_failed else value_or_error_message


def _compose_environment_selecting_repository(remote_url: str) -> dict[str, str]:
    return {**os.environ, "GH_REPO": remote_url}


def is_private_repository(remote_url: str) -> bool:
    environment = _compose_environment_selecting_repository(remote_url)
    return _read_from_github("repos/{owner}/{repo}", ".private", environment) == "true"


def read_profile_name() -> str:
    return _read_from_github("user", '.name // ""')
