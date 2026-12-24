import os

from github import fetch_profile_name


def read_personal_details() -> dict[str, str]:
    personal_details = {
        "account-email": os.environ.get("CLAUDE_CODE_USER_EMAIL", ""),
        "full-name": fetch_profile_name(),
    }
    return {detail_name: value for detail_name, value in personal_details.items() if value}
