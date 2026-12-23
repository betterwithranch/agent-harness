from repo_hooks import HookEvent, HookSettings
from repo_hooks.command_hook import CommandHook


def test_command_hooks_are_those_of_the_event_and_type():
    hooks = [{"type": "prompt", "prompt": "p"}, {"type": "command", "command": "true"}]
    settings = HookSettings({"Stop": [{"hooks": hooks}]})

    assert settings.command_hooks(HookEvent.STOP) == [CommandHook("true")]
    assert settings.command_hooks(HookEvent.SESSION_START) == []


def test_a_repository_without_settings_has_no_hooks(tmp_path):
    assert HookSettings.from_repository(tmp_path) == HookSettings({})
