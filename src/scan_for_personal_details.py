from github import fetch_profile_name, is_private_repository
from outgoing_commit_scanning import scan_outgoing_commits


def _compose_rule(rule_id: str, rule_field: str, value: str) -> str:
    return f"[[rules]]\nid = \"{rule_id}\"\n{rule_field} = '''(?i)\\Q{value}\\E'''\n"


def _compose_rules(personal_details: dict[str, str]) -> str:
    return "".join(
        _compose_rule(detail_name, "regex", value)
        + _compose_rule(f"{detail_name}-in-file-name", "path", value)
        for detail_name, value in personal_details.items()
        if value
    )


def scan_for_personal_details(
    remote_name: str, remote_url: str, pushed_shas: list[str], account_email: str
) -> int:
    if is_private_repository(remote_url):
        return 0
    rules = _compose_rules({"account-email": account_email, "full-name": fetch_profile_name()})
    if not rules:
        return 0
    return scan_outgoing_commits(remote_name, pushed_shas, rules)
