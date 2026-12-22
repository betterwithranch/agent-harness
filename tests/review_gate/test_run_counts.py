import os

import pytest
from gate import RunCounts


def test_counts_persist_for_a_new_instance_of_the_same_session(tmp_path):
    RunCounts(tmp_path, "session-a").add("code-review")
    RunCounts(tmp_path, "session-a").add("code-review")

    assert RunCounts(tmp_path, "session-a").of("code-review") == 2


def test_sessions_count_separately(tmp_path):
    first, second = "session-first", "session-second"
    RunCounts(tmp_path, first).add("code-review")

    assert RunCounts(tmp_path, second).of("code-review") == 0


def test_interrupted_write_keeps_the_previous_counts(tmp_path, monkeypatch):
    RunCounts(tmp_path, "session").add("code-review")

    def interrupted(*_):
        raise OSError

    monkeypatch.setattr(os, "replace", interrupted)
    with pytest.raises(OSError):
        RunCounts(tmp_path, "session").add("code-review")

    assert RunCounts(tmp_path, "session").of("code-review") == 1
    assert [path.name for path in tmp_path.iterdir()] == ["session.json"]
