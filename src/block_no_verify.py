import json
import re
import sys

from target_repository.hook_result import BLOCKING_EXIT_CODE

NO_VERIFY_BUT_NOT_NO_VERIFY_SIGNATURES = re.compile(r"--no-veri(?!fy-)")
NO_VERIFY_NOTICE = "`--no-verify` skips the git hooks. Run the command without `--no-verify`."


def main() -> int:
    command = json.load(sys.stdin)["tool_input"]["command"]
    if not NO_VERIFY_BUT_NOT_NO_VERIFY_SIGNATURES.search(command):
        return 0
    sys.stderr.write(NO_VERIFY_NOTICE)
    return BLOCKING_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
