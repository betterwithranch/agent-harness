import os

import pytest

from review_gate.run_counts import RunCounts


def test_counts_persist_for_a_new_instance_of_the_same_session(tmp_path):
    RunCounts(tmp_path, "session-a").increment("code-review")
    RunCounts(tmp_path, "session-a").increment("code-review")

    assert RunCounts(tmp_path, "session-a").count_of("code-review") == 2


def test_sessions_count_separately(tmp_path):
    first, second = "session-first", "session-second"
    RunCounts(tmp_path, first).increment("code-review")

    assert RunCounts(tmp_path, second).count_of("code-review") == 0


@pytest.fixture
def interrupted_write(tmp_path, monkeypatch):
    RunCounts(tmp_path, "session").increment("code-review")

    def raise_os_error(*_):
        raise OSError

    monkeypatch.setattr(os, "replace", raise_os_error)


@pytest.mark.usefixtures("interrupted_write")
def test_an_interrupted_write_keeps_the_previous_counts(tmp_path):
    with pytest.raises(OSError):
        RunCounts(tmp_path, "session").increment("code-review")

    assert RunCounts(tmp_path, "session").count_of("code-review") == 1


@pytest.mark.usefixtures("interrupted_write")
def test_an_interrupted_write_leaves_no_temporary_file(tmp_path):
    with pytest.raises(OSError):
        RunCounts(tmp_path, "session").increment("code-review")

    assert [path.name for path in tmp_path.iterdir()] == ["session.json"]
