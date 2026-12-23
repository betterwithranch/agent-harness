import json

import pytest
from declared_hook import DeclaredHook
from hook_outcome import HookOutcome


@pytest.mark.parametrize(
    ("matcher", "commands"),
    [(None, ["true"]), ("*", ["true"]), ("startup|resume", ["true"]), ("compact", [])],
)
def test_from_settings_keeps_the_groups_whose_matcher_matches_the_source(matcher, commands):
    group = {"matcher": matcher, "hooks": [{"type": "command", "command": "true"}]}

    hooks = DeclaredHook.from_settings(
        {"hooks": {"SessionStart": [group]}}, "SessionStart", "startup"
    )

    assert [hook.command for hook in hooks] == commands


def test_from_settings_has_no_hooks_when_all_are_disabled():
    settings = {
        "disableAllHooks": True,
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]},
    }

    assert DeclaredHook.from_settings(settings, "Stop") == []


def test_run_gives_the_hook_the_payload_and_the_repository(tmp_path):
    command = 'cat > "$CLAUDE_PROJECT_DIR/payload"'

    outcome = DeclaredHook("command", command, 10, ()).run("h", tmp_path, {"session_id": "s"})

    assert outcome == HookOutcome()
    assert json.loads((tmp_path / "payload").read_text()) == {
        "session_id": "s",
        "cwd": str(tmp_path),
    }


@pytest.mark.parametrize(
    ("hook", "message"),
    [
        (
            DeclaredHook("command", "true", 10, ("async",)),
            "h was not run: async is not supported.",
        ),
        (DeclaredHook("prompt", "", 10, ()), "h was not run: type prompt is not supported."),
        (
            DeclaredHook("command", "sleep 30 & sleep 30", 0.2, ()),
            "h `sleep 30 & sleep 30` timed out after 0.2 seconds.",
        ),
    ],
)
def test_run_says_why_a_hook_could_not_run(tmp_path, hook, message):
    assert hook.run("h", tmp_path, {}) == HookOutcome.failure(message)


def test_run_blocks_on_output_that_is_not_utf8(tmp_path):
    hook = DeclaredHook("command", "printf '\\377' >&2; exit 2", 10, ())

    assert hook.run("h", tmp_path, {}) == HookOutcome(
        "h `printf '\\377' >&2; exit 2`:\n\ufffd", succeeded=False
    )
