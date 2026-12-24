import json
import os
import sys

from push_hook_registration_record import PushHookRegistrationRecord
from push_hooks import format_registrations
from skill_run_tracking.run_count_store import PLUGIN_DATA_DIRECTORY_VARIABLE


def main() -> None:
    session_id = json.load(sys.stdin)["session_id"]
    registration_record = PushHookRegistrationRecord.for_session(os.environ, session_id)
    # A resumed session keeps its id, so an earlier start's record would vouch for this one.
    registration_record.delete()
    registration_commands = format_registrations(os.environ[PLUGIN_DATA_DIRECTORY_VARIABLE])
    with open(os.environ["CLAUDE_ENV_FILE"], "a", encoding="utf-8") as env_file:
        env_file.write(registration_commands)
    registration_record.save()


if __name__ == "__main__":
    main()
