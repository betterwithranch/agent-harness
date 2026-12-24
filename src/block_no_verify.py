import json
import sys

from target_repository.hook_result import BLOCKING_EXIT_CODE

SHORTEST_NO_VERIFY_FLAG = "--no-veri"
SIGNATURE_CHECK_FLAG = "--no-verify-signatures"
NO_VERIFY_NOTICE = "`--no-verify` skips the git hooks. Run the command without `--no-verify`."


def main() -> int:
    command = json.load(sys.stdin)["tool_input"]["command"]
    if SHORTEST_NO_VERIFY_FLAG not in command.replace(SIGNATURE_CHECK_FLAG, ""):
        return 0
    sys.stderr.write(NO_VERIFY_NOTICE)
    return BLOCKING_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
