import subprocess

import pytest

from hook_runner import StopDecision


@pytest.mark.parametrize(
    ("returncode", "stdout", "stderr", "block_reason"),
    [
        (2, "", "broken\n", "broken"),
        (0, '{"decision": "block", "reason": "fix it"}', "", "fix it"),
        (0, '{"systemMessage": "a warning"}', "", None),
        (0, "done", "", None),
        (1, "", "crashed", None),
    ],
)
def test_from_result_says_why_the_agent_must_keep_working(returncode, stdout, stderr, block_reason):
    result = subprocess.CompletedProcess("hook", returncode, stdout, stderr)

    assert StopDecision.from_result(result) == StopDecision(block_reason)
