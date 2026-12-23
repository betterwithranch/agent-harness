import json

import pytest
from hook_outcome import HookOutcome


@pytest.mark.parametrize(
    ("code", "stdout", "stderr", "outcome"),
    [
        (0, "", "", HookOutcome()),
        (0, "plain text", "", HookOutcome()),
        (2, "", "lint failed\n", HookOutcome("h:\nlint failed", succeeded=False)),
        (
            0,
            json.dumps({"decision": "block", "reason": "fix it"}),
            "",
            HookOutcome("h: fix it", succeeded=False),
        ),
        (
            0,
            json.dumps({"systemMessage": "not reviewed"}),
            "",
            HookOutcome(message="h: not reviewed"),
        ),
        (
            1,
            "",
            "no uv\n",
            HookOutcome(message="h failed with exit code 1: no uv", succeeded=False),
        ),
    ],
)
def test_from_exit_reads_a_finished_hook(code, stdout, stderr, outcome):
    assert HookOutcome.from_exit("h", code, stdout, stderr) == outcome
