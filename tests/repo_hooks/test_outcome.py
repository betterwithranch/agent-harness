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
            '{"decision": "block", "reason": "say "no""}',
            "",
            Report(
                messages=[
                    (
                        "h printed JSON that can't be parsed: "
                        "Expecting ',' delimiter: line 1 column 39 (char 38)"
                    )
                ],
                failed=True,
            ),
        ),
        (
            "Stop",
            0,
            textwrap.dedent("""\
                {"level": "info"}
                {"level": "done"}"""),
            "",
            Report(),
        ),
        (
            "SessionStart",
            0,
            textwrap.dedent("""\
                {"level": "info"}
                {"decision": "block"}"""),
            "",
            Report(
                messages=[
                    "h printed JSON that can't be parsed: Extra data: line 2 column 1 (char 18)"
                ],
                failed=True,
            ),
        ),
        ("SessionStart", 0, "[ready]", "", Report(context=["h: [ready]"])),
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
