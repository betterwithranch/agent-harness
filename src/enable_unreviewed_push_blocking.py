import os

from git_hook_registration.hook_exports import compose_push_hook_exports
from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE


def main() -> None:
    exports = compose_push_hook_exports(os.environ[PLUGIN_DATA_DIRECTORY_VARIABLE])
    with open(os.environ["CLAUDE_ENV_FILE"], "a", encoding="utf-8") as env_file:
        env_file.write(exports)


if __name__ == "__main__":
    main()
