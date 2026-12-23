import json

import pytest

from repo_hooks import HookOutcome


@pytest.mark.parametrize(
    ("code", "stdout", "stderr", "outcome"),
    [
        (0, "", "", HookOutcome()),
        (0, "plain text", "", HookOutcome()),
        (1, "{}", "", HookOutcome()),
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


@pytest.mark.parametrize(
    ("stdout", "outcome"),
    [
        (
            {"continue": False, "stopReason": "gave up", "decision": "block"},
            HookOutcome(stop_reason="h: gave up", succeeded=False),
        ),
        (
            {"hookSpecificOutput": {"additionalContext": "run the tests"}},
            HookOutcome(context="h: run the tests"),
        ),
    ],
)
def test_from_exit_reads_how_a_hook_steers_the_turn(stdout, outcome):
    assert HookOutcome.from_exit("h", 0, json.dumps(stdout), "") == outcome


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [
        (HookOutcome("h: fix it", succeeded=False), HookOutcome.failure("h: fix it")),
        (HookOutcome(context="h: more", stop_reason="h: stop"), HookOutcome()),
    ],
)
def test_as_set_up_only_tells_the_user(outcome, expected):
    assert outcome.as_set_up() == expected
