import sys

from commit_scanner import CommitScanner
from github import is_private_repository
from outgoing_push import OutgoingPush
from personal_details import read_personal_details


def main() -> int:
    push = OutgoingPush.from_hook_input(sys.argv, sys.stdin)
    forbidden_values = {} if is_private_repository(push.remote_url) else read_personal_details()
    return CommitScanner(forbidden_values).scan(push.find_new_commits())


if __name__ == "__main__":
    sys.exit(main())
