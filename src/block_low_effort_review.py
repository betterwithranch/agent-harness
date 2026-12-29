import json
import sys

from review_policy import EFFORT_REQUIREMENT, is_effort_too_low
from skill_run_tracking import SkillInvocation
from target_repository.hook_result import BLOCKING_EXIT_CODE


def main() -> int:
    invocation = SkillInvocation.from_hook_payload(json.load(sys.stdin))
    if not is_effort_too_low(invocation.skill_name, invocation.skill_args):
        return 0
    sys.stderr.write(EFFORT_REQUIREMENT)
    return BLOCKING_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
