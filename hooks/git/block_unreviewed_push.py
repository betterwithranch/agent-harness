import os
import sys

from review_gate.missing_skills import find_missing_skills, missing_skills_message
from review_gate.plugin_options import load_plugin_options
from review_gate.run_counts import RunCounts


def is_local_repository(url: str) -> bool:
    path = os.path.expanduser(url)
    repository_paths = (path, f"{path}.git")
    return url.startswith("file://") or any(map(os.path.isdir, repository_paths))


def main() -> None:
    session_id, _remote_name, url = sys.argv[1:]
    may_be_a_test_suite_repository = is_local_repository(url)
    if may_be_a_test_suite_repository:
        return
    options = load_plugin_options(os.environ)
    run_counts = RunCounts.for_session(os.environ, session_id)
    missing_skills = find_missing_skills(options.required_skills, run_counts)
    if missing_skills:
        sys.exit(f"Push blocked: {missing_skills_message(missing_skills, options.max_runs)}")


if __name__ == "__main__":
    main()
