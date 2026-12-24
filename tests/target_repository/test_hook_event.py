import json
from pathlib import Path

import pytest

from target_repository.claude_code_matcher import ClaudeCodeMatcher
from target_repository.hook_event import HookEvent


@pytest.mark.parametrize(
    ("payload", "matcher_value", "edited_file"),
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
def test_from_json_reads_the_matcher_value_and_the_edited_file(payload, matcher_value, edited_file):
    event = HookEvent.from_json(json.dumps(payload))

    assert (event.matcher_value, event.edited_file) == (matcher_value, edited_file)


def test_an_event_with_nothing_to_match_is_matched_by_every_matcher():
    assert HookEvent("Stop", None, None, "").is_matched_by(ClaudeCodeMatcher("Bash"))
