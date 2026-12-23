import os
import sys
from typing import NoReturn

from review_gate.missing_skills import find_missing_skills, missing_skills_message
from review_gate.run_counts import RunCounts
from review_gate.session_options import SessionOptions

SESSION_ID_VARIABLE = "CLAUDE_CODE_SESSION_ID"


def is_local_repository(url: str) -> bool:
    path = os.path.expanduser(url)
    repository_paths = (path, f"{path}.git")
    return url.startswith("file://") or any(map(os.path.isdir, repository_paths))


def _block(reason: str) -> NoReturn:
    sys.exit(f"Push blocked: {reason}")


def main() -> None:
    _remote_name, url = sys.argv[1:]
    if is_local_repository(url):
        return
    session_id = os.environ.get(SESSION_ID_VARIABLE)
    if not session_id:
        _block(f"{SESSION_ID_VARIABLE} isn't set, so this session's skill runs can't be found.")
    options = SessionOptions(os.environ, session_id).saved()
    if options is None:
        _block("no options were saved for this session. Start a new session.")
    run_counts = RunCounts.for_session(os.environ, session_id)
    missing_skills = find_missing_skills(options.required_skills, run_counts)
    if missing_skills:
        _block(missing_skills_message(missing_skills, options.max_runs))


if __name__ == "__main__":
    main()
