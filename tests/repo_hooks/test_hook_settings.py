import pytest
from conftest import command
from hook_settings import CommandHook, Rejected, declares_hooks, matches, parse


def stop_settings(*declared):
    return {"hooks": {"Stop": [{"hooks": list(declared)}]}}


@pytest.mark.parametrize(
    ("matcher", "subject", "expected"),
    [
        (None, "Edit", True),
        ("*", "Edit", True),
        ("Edit|Write", "Write", True),
        ("Edit, Write", "Write", True),
        ("Edit", "MultiEdit", False),
        ("Edit.*", "NotebookEdit", True),
    ],
)
def test_says_whether_a_matcher_matches_a_subject(matcher, subject, expected):
    assert matches(matcher, subject) is expected


class TestParse:
    @pytest.mark.parametrize(
        ("declared", "key", "name", "problem", "failed"),
        [
            (
                command("true", **{"if": "Edit(*.py)"}),
                '{"command": "true", "if": "Edit(*.py)", "type": "command"}',
                "hook `true`",
                "was not run: if is not supported.",
                False,
            ),
            (
                {"type": "prompt", "prompt": "x"},
                '{"prompt": "x", "type": "prompt"}',
                "hook `prompt`",
                "was not run: type prompt is not supported.",
                False,
            ),
            (
                command("true", timeout="5"),
                '{"command": "true", "timeout": "5", "type": "command"}',
                "hook `true`",
                "was not run: `timeout` must be a positive number.",
                True,
            ),
            (
                {"type": "command"},
                '{"type": "command"}',
                "hook `command`",
                "was not run: `command` must be a string.",
                True,
            ),
            (
                command("true", args="x"),
                '{"args": "x", "command": "true", "type": "command"}',
                "hook `true`",
                "was not run: `args` must be a list of strings.",
                True,
            ),
        ],
    )
    def test_rejects_a_hook_it_cannot_run_and_keeps_the_next(
        self, declared, key, name, problem, failed
    ):
        hooks = parse(stop_settings(declared, command("exit 2")), "Stop", None)

        kept = CommandHook('{"command": "exit 2", "type": "command"}', "exit 2", None, 600)
        assert hooks == [Rejected(key, name, problem, failed), kept]

    @pytest.mark.parametrize("field", ["async", "asyncRewake"])
    def test_keeps_a_hook_with_a_false_async_field(self, field):
        [hook] = parse(stop_settings(command("true", **{field: False})), "Stop", None)

        assert isinstance(hook, CommandHook)

    def test_skips_only_the_group_with_an_invalid_regular_expression(self):
        groups = [
            {"matcher": "(?<t>Edit)", "hooks": [command("false")]},
            {"matcher": "Edit", "hooks": [command("true")]},
        ]

        hooks = parse({"hooks": {"PostToolUse": groups}}, "PostToolUse", "Edit")

        problem = "was skipped: unknown extension ?<t at position 1"
        assert hooks == [
            Rejected("(?<t>Edit)", "matcher `(?<t>Edit)`", problem, failed=True),
            CommandHook('{"command": "true", "type": "command"}', "true", None, 600),
        ]


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        ({}, False),
        ({"hooks": {"Stop": []}}, True),
        ({"hooks": {"Stop": []}, "disableAllHooks": True}, False),
    ],
)
def test_says_whether_settings_declare_hooks(settings, expected):
    assert declares_hooks(settings) is expected
