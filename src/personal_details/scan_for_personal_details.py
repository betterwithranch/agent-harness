from github import is_private_repository, read_profile_name
from secret_scanning import scan_outgoing_commits


def _compose_content_rule(kind: str, value: str) -> str:
    return f"[[rules]]\nid = \"{kind}\"\nregex = '''(?i)\\Q{value}\\E'''\n"


def _compose_file_name_rule(kind: str, value: str) -> str:
    return f"[[rules]]\nid = \"{kind}-in-file-name\"\npath = '''(?i)\\Q{value}\\E'''\n"


def _compose_rules(personal_details: dict[str, str]) -> str:
    return "".join(
        _compose_content_rule(kind, value) + _compose_file_name_rule(kind, value)
        for kind, value in personal_details.items()
        if value
    )


def scan_for_personal_details(
    remote_name: str, remote_url: str, pushed_shas: list[str], account_email: str
) -> int:
    if is_private_repository(remote_url):
        return 0
    rules = _compose_rules({"account-email": account_email, "full-name": read_profile_name()})
    if not rules:
        return 0
    return scan_outgoing_commits(remote_name, pushed_shas, rules)
