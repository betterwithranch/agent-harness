import pytest
from conftest import command
from hook_settings import CommandHook, SettingsError, matches, parse


def stop_hooks(*declared):
    return parse({"hooks": {"Stop": [{"hooks": list(declared)}]}}, "Stop", None)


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
def test_says_whether_a_matcher_selects_a_subject(matcher, subject, expected):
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
        rejected, kept = stop_hooks(declared, command("exit 2"))

        assert (rejected.subject, rejected.problem, rejected.failed) == (name, problem, failed)
        assert kept.command == "exit 2"

    @pytest.mark.parametrize("field", ["async", "asyncRewake"])
    def test_keeps_a_hook_with_a_false_async_field(self, field):
        [hook] = stop_hooks(command("true", **{field: False}))

        assert isinstance(hook, CommandHook)

    def test_skips_only_the_group_with_an_unreadable_matcher(self):
        groups = [
            {"matcher": "(?<t>Edit)", "hooks": [command("false")]},
            {"matcher": "Edit", "hooks": [command("true")]},
        ]

        skipped, kept = parse({"hooks": {"PostToolUse": groups}}, "PostToolUse", "Edit")

        assert skipped.subject == "matcher `(?<t>Edit)`"
        assert kept.command == "true"

    def test_refuses_an_event_that_is_not_a_list(self):
        with pytest.raises(SettingsError, match=r"^`hooks.Stop` must be a list$"):
            parse({"hooks": {"Stop": "x"}}, "Stop", None)
