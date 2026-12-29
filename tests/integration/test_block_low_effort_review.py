import pytest

import block_low_effort_review
from review_policy import EFFORT_REQUIREMENT


@pytest.mark.parametrize(
    "event_fields",
    [
        {"command_name": "code-review", "command_args": "low --fix"},
        {"tool_input": {"skill": "code-review:code-review", "args": "low"}},
        {"tool_input": {"skill": "code-review"}},
    ],
    ids=["typed", "called", "called-without-args"],
)
def test_blocks_a_low_effort_review(run_hook_script, event_fields):
    result = run_hook_script(block_low_effort_review, event_fields)

    assert result.returncode == block_low_effort_review.BLOCKING_EXIT_CODE
    assert result.stderr == EFFORT_REQUIREMENT


def test_passes_a_review_with_enough_effort(run_hook_script):
    payload = {"tool_input": {"skill": "code-review", "args": "medium --fix"}}

    result = run_hook_script(block_low_effort_review, payload)

    assert result.returncode == 0
