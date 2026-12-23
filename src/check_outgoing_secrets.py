import sys

from commit_scanner import CommitScanner
from outgoing_push import OutgoingPush


def main() -> int:
    push = OutgoingPush.from_hook_input(sys.argv, sys.stdin)
    return CommitScanner.for_secrets().scan(push.find_new_commits())


if __name__ == "__main__":
    sys.exit(main())
