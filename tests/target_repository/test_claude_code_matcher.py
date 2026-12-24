import pytest

from target_repository.claude_code_matcher import ClaudeCodeMatcher


@pytest.mark.parametrize(
    ("pattern", "value", "matches"),
    [
        ("", "Edit", True),
        ("*", "Edit", True),
        ("startup|resume", "resume", True),
        ("Edit, Write", "Write", True),
        ("Edit", "NotebookEdit", False),
        ("Edit.*", "NotebookEdit", True),
        ("^Edit$", "NotebookEdit", False),
    ],
)
def test_matches(pattern, value, matches):
    assert ClaudeCodeMatcher(pattern).matches(value) is matches
