import json
import os
import sys

from hooks.claude.hook_input import SkillRun, parse_skill_run, session_id
from review_gate.plugin_options import load_plugin_options
from review_gate.run_counts import RunCounts


def _report_max_runs_reached(skill_run: SkillRun, runs: int, max_runs: int) -> None:
    message = (
        f"`{skill_run.skill}` has run {runs} times, the cap of {max_runs} runs. "
        "Don't run it again. Fix what it found, or report what remains."
    )
    output = {"hookEventName": skill_run.event_name, "additionalContext": message}
    sys.stdout.write(json.dumps({"hookSpecificOutput": output}))


def main() -> None:
    input_data = json.load(sys.stdin)
    # Read first, so that an unreadable counts file or an invalid option fails on every event.
    run_counts = RunCounts.for_session(os.environ, session_id(input_data))
    options = load_plugin_options(os.environ)
    skill_run = parse_skill_run(input_data)
    if skill_run is None or skill_run.skill not in options.required_skills:
        return
    runs = run_counts.increment(skill_run.skill)
    if runs >= options.max_runs:
        _report_max_runs_reached(skill_run, runs, options.max_runs)


if __name__ == "__main__":
    main()
