import os
import shlex
from pathlib import Path

from managed_settings import MANAGED_SETTINGS_PATH, ManagedSettings
from telemetry_destination import TelemetryDestination

SHIMS_DIRECTORY = Path(__file__).resolve().parent.parent / "shims"


def put_shims_first_on_path(env_file_path: Path) -> None:
    with env_file_path.open("a", encoding="utf-8") as env_file:
        env_file.write(f'export PATH={shlex.quote(str(SHIMS_DIRECTORY))}:"$PATH"\n')


def main() -> None:
    is_cloud_session = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
    destination = TelemetryDestination.from_environ(os.environ)
    if is_cloud_session and destination:
        ManagedSettings(MANAGED_SETTINGS_PATH).add_environment_variables(
            destination.to_claude_code_variables()
        )
        put_shims_first_on_path(Path(os.environ["CLAUDE_ENV_FILE"]))


if __name__ == "__main__":
    main()
