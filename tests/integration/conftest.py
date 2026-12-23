import io
import sys
from unittest.mock import Mock

import pytest

from outgoing_push import OutgoingPush


@pytest.fixture
def hook_input(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    ref_line = f"refs/heads/a {'a' * 40} refs/heads/a {'b' * 40}\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(ref_line))


@pytest.fixture
def new_commits(monkeypatch):
    commits = ["c" * 40]
    monkeypatch.setattr(OutgoingPush, "find_new_commits", Mock(return_value=commits))
    return commits
