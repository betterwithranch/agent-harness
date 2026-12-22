import json

import pytest
from conftest import command
from hook_settings import CommandHook, Rejected, declares_hooks, matches, parse


def stop_settings(*declared):
    return {"hooks": {"Stop": [{"hooks": list(declared)}]}}


def parsed(declared, text):
    return CommandHook(json.dumps(declared, sort_keys=True), text, None, 600)


@pytest.mark.parametrize(
    ("matcher", "subject", "expected"),
    [
        (None, "Edit", True),
        ("*", "Edit", True),
        ("Edit|Write", "Write", True),
        ("Edit, Write", "Write", True),
        ("Edit", "MultiEdit", False),
        ("^Multi.*", "MultiEdit", True),
        ("Edit.*", "NotebookEdit", True),
    ],
)
def test_a_matcher_matches_the_listed_subjects(matcher, subject, expected):
    assert matches(matcher, subject) is expected


class TestParse:
    @pytest.mark.parametrize(
        ("declared", "name", "problem", "failed"),
        [
            (
                command("true", **{"if": "Edit(*.py)"}),
                "hook `true`",
                "was not run: if is not supported.",
                False,
            ),
            (
                {"type": "prompt", "prompt": "x"},
                "hook `prompt`",
                "was not run: type prompt is not supported.",
                False,
            ),
            (
                command("true", timeout="5"),
                "hook `true`",
                "was not run: `timeout` must be a positive number.",
                True,
            ),
            (
                {"type": "command"},
                "hook `command`",
                "was not run: `command` must be a string.",
                True,
            ),
            (
                command("true", args="x"),
                "hook `true`",
                "was not run: `args` must be a list of strings.",
                True,
            ),
            ("true", "hook", "was not run: not an object.", True),
            (None, "hook", "was not run: not an object.", True),
        ],
    )
    def test_rejects_a_hook_it_cannot_run_and_keeps_the_next(self, declared, name, problem, failed):
        hooks = parse(stop_settings(declared, command("exit 2")), "Stop", None)

        rejected = Rejected(json.dumps(declared, sort_keys=True), name, problem, failed)
        assert hooks == [rejected, parsed(command("exit 2"), "exit 2")]

    @pytest.mark.parametrize("field", ["async", "asyncRewake"])
    def test_keeps_a_hook_with_a_false_async_field(self, field):
        declared = command("true", **{field: False})

        assert parse(stop_settings(declared), "Stop", None) == [parsed(declared, "true")]

    def test_skips_only_the_group_with_an_invalid_regular_expression(self):
        groups = [
            {"matcher": "(?<t>Edit)", "hooks": [command("false")]},
            {"matcher": "Edit", "hooks": [command("true")]},
        ]

        hooks = parse({"hooks": {"PostToolUse": groups}}, "PostToolUse", "Edit")

        problem = "was skipped: unknown extension ?<t at position 1"
        assert hooks == [
            Rejected("(?<t>Edit)", "matcher `(?<t>Edit)`", problem, failed=True),
            parsed(command("true"), "true"),
        ]


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        ({}, False),
        ({"hooks": {}}, False),
        ({"hooks": {"Stop": []}}, True),
        ({"hooks": {"Stop": []}, "disableAllHooks": True}, False),
    ],
)
def test_says_whether_settings_declare_hooks(settings, expected):
    assert declares_hooks(settings) is expected
