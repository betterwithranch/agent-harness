from hook_discovery import DeclaredHooks, HookEvent


def test_shell_commands_are_the_events_command_hooks():
    hooks = [{"type": "prompt", "prompt": "p"}, {"type": "command", "command": "true"}]
    declared_hooks = DeclaredHooks({"Stop": [{"hooks": hooks}]})

    assert declared_hooks.shell_commands(HookEvent.STOP) == ["true"]
    assert declared_hooks.shell_commands(HookEvent.SESSION_START) == []


def test_a_repository_without_settings_declares_no_hooks(tmp_path):
    assert DeclaredHooks.from_repository(tmp_path) == DeclaredHooks({})
