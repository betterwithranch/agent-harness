from target_repository import Hook, HookEvent, Hooks, Repository


def test_on_gives_the_hooks_of_the_event():
    hooks = Hooks({"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]})

    assert hooks.on(HookEvent.STOP) == [Hook("true")]
    assert hooks.on(HookEvent.SESSION_START) == []


def test_a_repository_without_settings_has_no_hooks(tmp_path):
    assert Hooks.from_repository(Repository(tmp_path)) == Hooks({})
