import pytest

from target_repository.matcher import Matcher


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
        ("Bash", None, True),
    ],
)
def test_matches(pattern, value, matches):
    assert Matcher(pattern).matches(value) is matches
