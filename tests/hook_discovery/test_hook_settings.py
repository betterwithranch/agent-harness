from hook_discovery import HookEvent, HookSettings


def test_commands_are_those_of_the_event_and_type():
    hooks = [{"type": "prompt", "prompt": "p"}, {"type": "command", "command": "true"}]
    settings = HookSettings({"Stop": [{"hooks": hooks}]})

    assert settings.commands(HookEvent.STOP) == ["true"]
    assert settings.commands(HookEvent.SESSION_START) == []


def test_a_repository_without_settings_has_no_hooks(tmp_path):
    assert HookSettings.from_repository(tmp_path) == HookSettings({})
