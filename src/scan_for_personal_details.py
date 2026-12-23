from github import fetch_profile_name, is_private_repository
from outgoing_commit_scanning import compose_search_rules, scan_outgoing_commits


def scan_for_personal_details(
    remote_name: str, remote_url: str, pushed_shas: list[str], account_email: str
) -> int:
    if is_private_repository(remote_url):
        return 0
    personal_details = {"account-email": account_email, "full-name": fetch_profile_name()}
    known_details = {detail_name: value for detail_name, value in personal_details.items() if value}
    if not known_details:
        return 0
    return scan_outgoing_commits(remote_name, pushed_shas, compose_search_rules(known_details))
