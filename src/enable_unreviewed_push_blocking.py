import os
from pathlib import Path

from git_hook_registration import compose_git_hook_command, compose_git_hook_exports
from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE

BLOCK_UNREVIEWED_PUSH_SCRIPT = Path(__file__).with_name("block_unreviewed_push.py")


def main() -> None:
    # git runs the hook from a shell command, which doesn't get the plugin's variables.
    plugin_variables = {PLUGIN_DATA_DIRECTORY_VARIABLE: os.environ[PLUGIN_DATA_DIRECTORY_VARIABLE]}
    command = compose_git_hook_command(BLOCK_UNREVIEWED_PUSH_SCRIPT, plugin_variables)
    with open(os.environ["CLAUDE_ENV_FILE"], "a", encoding="utf-8") as env_file:
        env_file.write(compose_git_hook_exports("block-unreviewed-push", "pre-push", command))


if __name__ == "__main__":
    main()
