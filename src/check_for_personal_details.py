import os
import sys

from github import is_private_repository, read_profile_name
from outgoing_commits import parse_pushed_commit_ids, read_outgoing_text
from personal_details import compose_personal_details_notice, find_personal_details


def main() -> None:
    remote_name, remote_url = sys.argv[1:]
    if is_private_repository(remote_url):
        return
    personal_details = {
        "account email": os.environ.get("CLAUDE_CODE_USER_EMAIL", ""),
        "full name": read_profile_name(),
    }
    outgoing_text = read_outgoing_text(remote_name, parse_pushed_commit_ids(sys.stdin.read()))
    found_kinds = find_personal_details(outgoing_text, personal_details)
    if found_kinds:
        sys.exit(compose_personal_details_notice(found_kinds))


if __name__ == "__main__":
    main()
