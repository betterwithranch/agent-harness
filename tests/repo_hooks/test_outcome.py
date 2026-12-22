import json
import textwrap

import pytest
from outcome import interpret
from report import Report

BLOCK = json.dumps({"decision": "block", "reason": "no"})
END_TURN = json.dumps({"continue": False, "stopReason": "enough"})


@pytest.mark.parametrize(
    ("event", "code", "stdout", "stderr", "expected"),
    [
        (
            "Stop",
            2,
            "",
            "bad",
            Report(
                reasons=[
                    textwrap.dedent("""\
                        h:
                        bad""")
                ],
                failed=True,
            ),
        ),
        ("Stop", 0, BLOCK, "", Report(reasons=["h: no"])),
        ("Stop", 1, "", "bad", Report(messages=["h failed with exit code 1: bad"], failed=True)),
        (
            "Stop",
            2,
            "",
            "No such file",
            Report(messages=["h failed with exit code 2: No such file"], failed=True),
        ),
        ("Stop", 0, END_TURN, "", Report(stop_reasons=["h: enough"])),
        (
            "Stop",
            0,
            '{"decision": "block", "reason": "no", "hookSpecificOutput": "oops"}',
            "",
            Report(reasons=["h: no"]),
        ),
        ("SessionStart", 0, BLOCK, "", Report()),
        ("SessionStart", 0, END_TURN, "", Report()),
        ("SessionStart", 1, "{}", "", Report()),
        ("SessionStart", 0, "ready", "", Report(context=["h: ready"])),
        (
            "SessionStart",
            2,
            "",
            "bad",
            Report(messages=["h failed with exit code 2: bad"], failed=True),
        ),
    ],
)
def test_reads_a_finished_hook(event, code, stdout, stderr, expected):
    assert interpret(event, "h", code, stdout, stderr) == expected
