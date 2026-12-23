import os
import shutil
import subprocess


def _read_from_github(endpoint: str, field: str, environment: dict[str, str] | None = None) -> str:
    if not shutil.which("gh"):
        return ""
    command = ["gh", "api", endpoint, "--jq", field]
    result = subprocess.run(command, env=environment, capture_output=True, text=True, check=False)
    # A failed request prints its error to stdout.
    return result.stdout.strip() if result.returncode == 0 else ""


def is_private_repository(remote_url: str) -> bool:
    # gh fills `{owner}` and `{repo}` from GH_REPO. A URL works there, though only OWNER/REPO
    # is documented.
    environment = {**os.environ, "GH_REPO": remote_url}
    return _read_from_github("repos/{owner}/{repo}", ".private", environment) == "true"


def read_profile_name() -> str:
    return _read_from_github("user", '.name // ""')
