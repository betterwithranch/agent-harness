import os
import sys

from outgoing_content import parse_pushed_object_ids, read_outgoing_content
from private_data import compose_private_data_notice, find_private_data


def main() -> None:
    remote_name = sys.argv[1]
    outgoing_content = read_outgoing_content(remote_name, parse_pushed_object_ids(sys.stdin.read()))
    findings = find_private_data(outgoing_content, os.environ.get("CLAUDE_CODE_USER_EMAIL"))
    if findings:
        sys.exit(compose_private_data_notice(findings))


if __name__ == "__main__":
    main()
