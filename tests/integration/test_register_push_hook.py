from run_hook_script import run_hook_script

import register_push_hook
from push_hooks import format_push_hook_registration_commands


def test_keeps_what_the_env_file_already_has_when_registering_the_push_hook(
    tmp_path, plugin_data_directory, monkeypatch
):
    env_file_path = tmp_path / "env.sh"
    existing_content = "export SET_BY_ANOTHER_HOOK=1\n"
    env_file_path.write_text(existing_content)
    monkeypatch.setenv("CLAUDE_ENV_FILE", str(env_file_path))

    run_hook_script(register_push_hook, {}).check_returncode()

    registration_commands = format_push_hook_registration_commands(str(plugin_data_directory))
    assert env_file_path.read_text() == existing_content + registration_commands
