import sys

from parse_pushed_shas import parse_pushed_shas
from outgoing_commit_scanning import scan_outgoing_commits


def main() -> None:
    remote_name = sys.argv[1]
    sys.exit(scan_outgoing_commits(remote_name, parse_pushed_shas(sys.stdin)))


if __name__ == "__main__":
    main()
