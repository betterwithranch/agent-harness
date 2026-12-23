import sys

from outgoing_commit_scanning import scan_outgoing_commits
from parse_pushed_shas import parse_pushed_shas


def main() -> int:
    remote_name = sys.argv[1]
    return scan_outgoing_commits(remote_name, parse_pushed_shas(sys.stdin))


if __name__ == "__main__":
    sys.exit(main())
