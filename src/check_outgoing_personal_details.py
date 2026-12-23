import os
import sys

from parse_pushed_shas import parse_pushed_shas
from personal_details import scan_for_personal_details


def main() -> None:
    remote_name, remote_url = sys.argv[1:]
    account_email = os.environ.get("CLAUDE_CODE_USER_EMAIL", "")
    sys.exit(
        scan_for_personal_details(
            remote_name, remote_url, parse_pushed_shas(sys.stdin), account_email
        )
    )


if __name__ == "__main__":
    main()
