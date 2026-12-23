from run_hook_script import run_hook_script

import register_push_hook
from push_hook_git_config import compose_push_hook_registration


def test_keeps_what_the_env_file_already_has_when_registering_the_push_hook(
    tmp_path, plugin_data_directory, monkeypatch
):
    env_file_path = tmp_path / "env.sh"
    existing_content = "export SET_BY_ANOTHER_HOOK=1\n"
    env_file_path.write_text(existing_content)
    monkeypatch.setenv("CLAUDE_ENV_FILE", str(env_file_path))

    run_hook_script(register_push_hook, {}).check_returncode()

    registration = compose_push_hook_registration(str(plugin_data_directory))
    assert env_file_path.read_text() == existing_content + registration
