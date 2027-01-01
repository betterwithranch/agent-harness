import os
import shlex
from pathlib import Path

from managed_settings import MANAGED_SETTINGS_PATH, ManagedSettings
from telemetry_destination import TelemetryDestination

STAND_INS_DIRECTORY = Path(__file__).resolve().parent.parent / "stand_ins"


def put_stand_ins_first_on_path(env_file_path: Path) -> None:
    with env_file_path.open("a", encoding="utf-8") as env_file:
        env_file.write(f'export PATH={shlex.quote(str(STAND_INS_DIRECTORY))}:"$PATH"\n')


def main() -> None:
    is_cloud_session = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
    destination = TelemetryDestination.from_environ(os.environ)
    if is_cloud_session and destination:
        ManagedSettings(MANAGED_SETTINGS_PATH).add_environment_variables(
            destination.to_claude_code_variables()
        )
        put_stand_ins_first_on_path(Path(os.environ["CLAUDE_ENV_FILE"]))


if __name__ == "__main__":
    main()
