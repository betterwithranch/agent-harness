import sys

from commit_scanner import find_values
from github import is_private_repository
from outgoing_push import OutgoingPush
from personal_details import read_personal_details


def main() -> int:
    push = OutgoingPush.from_hook_input(sys.argv, sys.stdin)
    if is_private_repository(push.remote_url):
        return 0
    return find_values(push.find_new_commits(), read_personal_details())


if __name__ == "__main__":
    sys.exit(main())
