import json
from pathlib import Path

import pytest

from target_repository.hook_event import HookEvent
from target_repository.matcher import Matcher


@pytest.mark.parametrize(
    ("payload", "matched_value", "edited_file"),
    [
        ({"hook_event_name": "SessionStart", "source": "resume"}, "resume", None),
        (
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "Edit",
                "tool_input": {"file_path": "/work/app/a.py"},
            },
            "Edit",
            Path("/work/app/a.py"),
        ),
        ({"hook_event_name": "Stop"}, None, None),
    ],
)
def test_from_stdin_reads_what_selects_the_hooks(payload, matched_value, edited_file):
    event = HookEvent.from_stdin(json.dumps(payload))

    assert (event.matched_value, event.edited_file) == (matched_value, edited_file)


def test_an_event_with_nothing_to_match_selects_every_matcher():
    assert HookEvent("Stop", None, None, "").selects(Matcher("Bash"))
