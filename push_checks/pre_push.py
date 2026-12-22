import os
import sys
from collections.abc import Iterable
from pathlib import Path

import review_gate_on_sys_path  # noqa: F401
from config import session_gate
from refusal import Refusal
from session_record import SessionRecord


def stays_on_this_machine(url: str) -> bool:
    """A push to a local directory publishes nothing, and test suites make many of them."""
    # Git also finds `repository.git` when `repository` is named.
    path = os.path.expanduser(url)
    directories = (Path(path), Path(f"{path}.git"))
    return url.startswith("file://") or any(path.is_dir() for path in directories)


def publishes(line: bytes) -> bool:
    """Whether a line of the hook's input sends anything, rather than deleting a ref."""
    # The first field is the refspec as typed, which may hold spaces.
    # Only a space separates them: a ref name can hold other blank characters.
    _, local_sha, _, _ = line.rsplit(b" ", 3)
    return bool(local_sha.strip(b"0"))


def refusal(url: str, lines: Iterable[bytes], record_path: Path) -> str | None:
    if stays_on_this_machine(url) or not any(map(publishes, lines)):
        return None
    record = SessionRecord.read(record_path)
    missing = session_gate(record.session_id, record.environ).missing_reviews()
    return missing.message if missing else None


def main() -> None:
    record_path, _, url = sys.argv[1:4]
    try:
        message = refusal(url, sys.stdin.buffer, Path(record_path))
    except Exception as error:  # noqa: BLE001
        # Git refuses the push either way. This says why in one line.
        crash = Refusal(f"the check crashed with {type(error).__name__}.")
        message = crash.message_to_pass_on
    if message:
        sys.exit(message)


if __name__ == "__main__":
    main()
