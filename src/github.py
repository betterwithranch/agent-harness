import os
import shutil
import subprocess


def _fetch_field(endpoint: str, jq_filter: str, environment: dict[str, str] | None = None) -> str:
    if not shutil.which("gh"):
        return ""
    command = ["gh", "api", endpoint, "--jq", jq_filter]
    result = subprocess.run(command, env=environment, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def is_private_repository(remote_url: str) -> bool:
    environment = {**os.environ, "GH_REPO": remote_url}
    return _fetch_field("repos/{owner}/{repo}", ".private", environment) == "true"


def fetch_profile_name() -> str:
    return _fetch_field("user", '.name // ""')
