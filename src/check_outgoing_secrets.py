import sys

from commit_scanner import find_secrets
from outgoing_push import OutgoingPush


def main() -> int:
    push = OutgoingPush.from_hook_input(sys.argv, sys.stdin)
    return find_secrets(push.find_new_commits())


if __name__ == "__main__":
    sys.exit(main())
