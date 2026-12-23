import json
import os
import shlex
import sys
from pathlib import Path

from review_gate.git import Git
from review_gate.plugin_options import LIST_SEPARATOR, load_plugin_options
from review_gate.run_counts import DATA_DIRECTORY_VARIABLE

GIT_SETTINGS_SCRIPT = Path(__file__).resolve().parents[1] / "git" / "export_git_settings.sh"
BASH_LINE_ENDING = "\n"


def _source_git_settings_in_session_shells() -> None:
    options = load_plugin_options(os.environ)
    arguments = (
        GIT_SETTINGS_SCRIPT.as_posix(),
        os.environ[DATA_DIRECTORY_VARIABLE],
        sys.executable,
        str(options.max_runs),
        LIST_SEPARATOR.join(options.required_skills),
    )
    env_file_path = os.environ["CLAUDE_ENV_FILE"]
    with open(env_file_path, "a", encoding="utf-8", newline=BASH_LINE_ENDING) as env_file:
        env_file.write(f". {shlex.join(arguments)}\n")


def main() -> None:
    git = Git()
    if not git.supports_config_hooks:
        sys.stdout.write(json.dumps({"systemMessage": git.upgrade_required_message}))
        return
    _source_git_settings_in_session_shells()


if __name__ == "__main__":
    main()
