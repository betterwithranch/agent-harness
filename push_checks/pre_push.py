import os
import sys
from collections.abc import Iterable
from pathlib import Path

import review_gate_on_sys_path  # noqa: F401
from betterleaks import MissingScanner, ScannerError
from config import session_gate
from data_scan import DataScan, block_message
from git_command import GitError
from git_text import GitText
from missing_prerequisites import MissingPrerequisites, Prerequisite
from notice import Notice
from private_data import PrivateData
from push import Push
from refusal import Refusal
from session_record import SessionRecord


def stays_on_this_machine(url: str) -> bool:
    """A push to a local directory publishes nothing, and test suites make many of them."""
    return url.startswith("file://") or Path(url).is_dir()


def refusal(url: str, lines: Iterable[str], record_path: Path) -> str | None:
    if stays_on_this_machine(url):
        return None
    items = Push.from_hook_input(url, lines).published_items()
    if not items:
        return None
    record = SessionRecord.read(record_path)
    found = DataScan(PrivateData.from_environ(os.environ)).redacted_findings(items)
    if found:
        return block_message(found)
    missing = session_gate(record.session_id, record.environ).missing_reviews()
    return missing.message if missing else None


def main() -> None:
    record_path, _, url = sys.argv[1:4]
    try:
        lines = (GitText(line).text for line in sys.stdin.buffer)
        message = refusal(url, lines, Path(record_path))
    except MissingScanner:
        notice = Notice.beside(Path(record_path))
        message = MissingPrerequisites((Prerequisite.SCANNER,)).refuse(notice)
    except (GitError, ScannerError) as error:
        message = Refusal(f"it couldn't be checked, because {error}.").message
    except Exception as error:  # noqa: BLE001
        # A traceback can quote a file name or an address, so only its type is shown.
        crash = Refusal(f"the check crashed with {type(error).__name__}.")
        message = crash.message_to_pass_on
    if message:
        sys.exit(message)


if __name__ == "__main__":
    main()
