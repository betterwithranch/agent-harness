import json
import os
import sys

from hook_payload import HookPayload
from notice import Notice
from session_record import SessionRecord


def main() -> None:
    session_id = HookPayload.read(sys.stdin).session_id
    message = Notice.beside(SessionRecord.path_for(os.environ, session_id)).take()
    if message:
        sys.stdout.write(json.dumps({"systemMessage": message}))


if __name__ == "__main__":
    main()
