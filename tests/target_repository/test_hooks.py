from target_repository.hook import Hook
from target_repository.hook_event import HookEvent
from target_repository.hooks import Hooks
from target_repository.repository import Repository


def test_for_event_gives_the_hooks_of_that_event(tmp_path, create_repository):
    app = create_repository(tmp_path / "app", SessionStart="setup", Stop="check")

    hooks = Hooks.from_repository(Repository(app))

    assert hooks.for_event(HookEvent("Stop", None, None, "")) == [Hook("check")]


def test_for_event_leaves_out_the_hooks_whose_matcher_does_not_match():
    hooks = Hooks(
        {
            "PostToolUse": [
                {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "format"}]},
                {"matcher": "Bash", "hooks": [{"type": "command", "command": "audit"}]},
            ]
        }
    )

    assert hooks.for_event(HookEvent("PostToolUse", "Edit", None, "")) == [Hook("format")]


def test_for_event_leaves_out_the_hooks_that_are_not_commands():
    hooks = Hooks({"Stop": [{"hooks": [{"type": "prompt", "prompt": "check"}]}]})

    assert hooks.for_event(HookEvent("Stop", None, None, "")) == []


def test_a_repository_without_settings_has_no_hooks(tmp_path):
    hooks = Hooks.from_repository(Repository(tmp_path))

    assert hooks.for_event(HookEvent("Stop", None, None, "")) == []
