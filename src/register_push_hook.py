import os

from git_hook_setup.push_hook_registration import compose_push_hook_registration
from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE


def main() -> None:
    registration_commands = compose_push_hook_registration(
        os.environ[PLUGIN_DATA_DIRECTORY_VARIABLE]
    )
    with open(os.environ["CLAUDE_ENV_FILE"], "a", encoding="utf-8") as env_file:
        env_file.write(registration_commands)


if __name__ == "__main__":
    main()
