import re
import shutil
import subprocess

REPOSITORY_URL = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(\.git)?/?$")


def _read_from_github(endpoint: str, field: str) -> str:
    if not shutil.which("gh"):
        return ""
    command = ["gh", "api", endpoint, "--jq", field]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    # A failed request prints its error to stdout.
    return result.stdout.strip() if result.returncode == 0 else ""


def is_private_repository(remote_url: str) -> bool:
    repository = REPOSITORY_URL.search(remote_url)
    return bool(repository) and _read_from_github(f"repos/{repository[1]}", ".private") == "true"


def read_profile_name() -> str:
    return _read_from_github("user", '.name // ""')
