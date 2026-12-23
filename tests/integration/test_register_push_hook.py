from hook_process import HookProcess

import register_push_hook
from push_hook_git_config import compose_push_hook_registration


def test_appends_the_registration_to_the_session_env_file(tmp_path, plugin_environ):
    env_file_path = tmp_path / "env.sh"
    env_file_path.write_text("export ALREADY_THERE=1\n")
    environ = plugin_environ | {"CLAUDE_ENV_FILE": str(env_file_path)}

    HookProcess(register_push_hook, environ).run({}).check_returncode()

    assert env_file_path.read_text() == "export ALREADY_THERE=1\n" + compose_push_hook_registration(
        plugin_environ["CLAUDE_PLUGIN_DATA"]
    )
