import pytest
from hook_settings import matches


@pytest.mark.parametrize(
    ("matcher", "subject", "expected"),
    [
        (None, "Edit", True),
        ("*", "Edit", True),
        ("Edit|Write", "Write", True),
        ("Edit, Write", "Write", True),
        ("Edit", "MultiEdit", False),
        ("^Multi.*", "MultiEdit", True),
        ("Edit.*", "NotebookEdit", True),
    ],
)
def test_matches_as_claude_code_does(matcher, subject, expected):
    assert matches(matcher, subject) is expected
