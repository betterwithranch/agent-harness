import pytest

from repo_hooks import CommandHook, HookEvent, HookSettings


@pytest.mark.parametrize(
    ("matcher", "hooks"),
    [
        (None, [CommandHook("true")]),
        ("*", [CommandHook("true")]),
        ("startup|resume", [CommandHook("true")]),
        ("resume, startup", [CommandHook("true")]),
        ("start.*", [CommandHook("true")]),
        ("start", []),
        ("compact", []),
    ],
)
def test_command_hooks_keeps_the_groups_whose_matcher_matches_the_source(matcher, hooks):
    group = {"matcher": matcher, "hooks": [{"type": "command", "command": "true"}]}
    settings = {"hooks": {"SessionStart": [group]}}

    assert HookSettings(settings).command_hooks(HookEvent.SESSION_START, "startup") == hooks


def test_command_hooks_skips_only_the_group_with_an_invalid_matcher():
    declared = [{"type": "command", "command": "true"}]
    groups = [{"matcher": "*startup", "hooks": declared}, {"hooks": declared}]

    hooks = HookSettings({"hooks": {"SessionStart": groups}}).command_hooks(
        HookEvent.SESSION_START, "startup"
    )

    assert hooks == [
        CommandHook(
            "", rejection="matcher `*startup` was skipped: nothing to repeat at position 0"
        ),
        CommandHook("true"),
    ]


@pytest.mark.parametrize(
    ("declared", "hook"),
    [
        ("x", CommandHook("", rejection="a hook that is not an object was not run.")),
        (
            {"type": "prompt"},
            CommandHook("", rejection="a hook was not run: type prompt is not supported."),
        ),
        (
            {"type": "command", "command": "true", "async": True},
            CommandHook("", rejection="a hook was not run: async is not supported."),
        ),
        ({"type": "command", "command": "true", "async": False}, CommandHook("true")),
        (
            {"type": "command", "command": "true", "shell": "powershell"},
            CommandHook("", rejection="a hook was not run: shell powershell is not supported."),
        ),
        (
            {"type": "command"},
            CommandHook("", rejection="a hook was not run: `command` must be a string."),
        ),
        (
            {"type": "command", "command": "true", "timeout": "5"},
            CommandHook("true", rejection="`true` was not run: invalid `timeout`."),
        ),
    ],
)
def test_command_hooks_rejects_only_what_it_cannot_run(declared, hook):
    settings = {"hooks": {"Stop": [{"hooks": [declared]}]}}

    assert HookSettings(settings).command_hooks(HookEvent.STOP) == [hook]


def test_command_hooks_leaves_out_a_hook_with_an_if_condition():
    declared = {"type": "command", "command": "true", "if": "Bash(git *)"}
    settings = {"hooks": {"Stop": [{"hooks": [declared]}]}}

    assert HookSettings(settings).command_hooks(HookEvent.STOP) == []


def test_command_hooks_has_no_hooks_when_all_are_disabled():
    settings = {
        "disableAllHooks": True,
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]},
    }

    assert HookSettings(settings).command_hooks(HookEvent.STOP) == []


@pytest.mark.parametrize(
    ("text", "settings"),
    [("", {}), (" \t ", {}), ('{"hooks": {}}', {"hooks": {}})],
)
def test_from_text_reads_blank_settings_as_none(text, settings):
    assert HookSettings.from_text(text) == HookSettings(settings)
