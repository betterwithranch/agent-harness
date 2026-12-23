from hook_process import HookProcess

import register_push_hook
from push_hook_git_config import compose_push_hook_registration


def test_keeps_what_the_env_file_already_has_when_registering_the_push_hook(
    tmp_path, plugin_environ
):
    env_file_path = tmp_path / "env.sh"
    existing_content = "export SET_BY_ANOTHER_HOOK=1\n"
    env_file_path.write_text(existing_content)
    environ = plugin_environ | {"CLAUDE_ENV_FILE": str(env_file_path)}

    HookProcess(register_push_hook, environ).run({}).check_returncode()

    registration = compose_push_hook_registration(plugin_environ["CLAUDE_PLUGIN_DATA"])
    assert env_file_path.read_text() == existing_content + registration
