import json
import sys

from push_hook_bypass import skips_push_hooks
from target_repository.hook_result import BLOCKING_EXIT_CODE

SKIPPED_HOOKS_NOTICE = "`git push --no-verify` skips the push checks. Push without `--no-verify`."


def main() -> int:
    command = json.load(sys.stdin)["tool_input"]["command"]
    if not skips_push_hooks(command):
        return 0
    sys.stderr.write(SKIPPED_HOOKS_NOTICE)
    return BLOCKING_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
