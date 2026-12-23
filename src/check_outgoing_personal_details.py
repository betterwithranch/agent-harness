import sys

from commit_scanner import CommitScanner
from github import is_private_repository
from outgoing_push import OutgoingPush
from personal_details import read_personal_details


def main() -> int:
    push = OutgoingPush.from_hook_input(sys.argv, sys.stdin)
    if is_private_repository(push.remote_url):
        return 0
    return CommitScanner.for_personal_details(read_personal_details()).scan(push.find_new_commits())


if __name__ == "__main__":
    sys.exit(main())
