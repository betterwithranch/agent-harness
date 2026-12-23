import os
import sys

from parse_pushed_shas import parse_pushed_shas
from scan_for_personal_details import scan_for_personal_details


def main() -> int:
    remote_name, remote_url = sys.argv[1:]
    account_email = os.environ.get("CLAUDE_CODE_USER_EMAIL", "")
    return scan_for_personal_details(
        remote_name, remote_url, parse_pushed_shas(sys.stdin), account_email
    )


if __name__ == "__main__":
    sys.exit(main())
