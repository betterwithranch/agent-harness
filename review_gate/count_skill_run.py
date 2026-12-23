import json
import os
import sys

from hook_input import SkillRun, parse_skill_run, session_id
from plugin_options import load_plugin_options
from run_counts import RunCounts


def _report_max_runs(skill_run: SkillRun, runs: int, max_runs: int) -> None:
    if runs < max_runs:
        return
    message = (
        f"`{skill_run.skill}` has run {runs} times, and the maximum is {max_runs}. "
        "Don't run it again. Fix what it found, or report what remains."
    )
    output = {"hookEventName": skill_run.event_name, "additionalContext": message}
    sys.stdout.write(json.dumps({"hookSpecificOutput": output}))


def main() -> None:
    input_data = json.load(sys.stdin)
    skill_run = parse_skill_run(input_data)
    if skill_run is None:
        return
    options = load_plugin_options(os.environ)
    if skill_run.skill not in options.required_skills:
        return
    run_counts = RunCounts.for_session(os.environ, session_id(input_data))
    _report_max_runs(skill_run, run_counts.increment(skill_run.skill), options.max_runs)


if __name__ == "__main__":
    main()
