import json
import sys

from target_repository.hook_result import BLOCKING_EXIT_CODE

SKIPPED_HOOKS_NOTICE = "`git push --no-verify` skips the push checks. Push without `--no-verify`."


def main() -> int:
    command = json.load(sys.stdin)["tool_input"]["command"]
    # Claude Code's `if` also runs this hook for commands it can't match, such as `echo $(date)`.
    if "push" not in command or "--no-verify" not in command:
        return 0
    sys.stderr.write(SKIPPED_HOOKS_NOTICE)
    return BLOCKING_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
