import shlex
from collections.abc import Mapping

BASH_LINE_ENDING = "\n"


def _git_config_exports(settings: Mapping[str, str]) -> str:
    setting_count = len(settings)
    lines = [f"export GIT_CONFIG_COUNT=$((${{GIT_CONFIG_COUNT:-0}} + {setting_count}))"]
    for position, (key, value) in enumerate(settings.items()):
        index_expression = f"$((GIT_CONFIG_COUNT - {setting_count - position}))"
        lines.append(f'export "GIT_CONFIG_KEY_{index_expression}={key}"')
        lines.append(f'export "GIT_CONFIG_VALUE_{index_expression}="{shlex.quote(value)}')
    return "".join(f"{line}\n" for line in lines)


class SessionEnvFile:
    def __init__(self, environ: Mapping[str, str]) -> None:
        self._path = environ["CLAUDE_ENV_FILE"]

    def add_git_settings(self, settings: Mapping[str, str]) -> None:
        with open(self._path, "a", encoding="utf-8", newline=BASH_LINE_ENDING) as env_file:
            env_file.write(_git_config_exports(settings))
