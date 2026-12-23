import os

import pytest

from review_gate import RunCountsFile, RunCountTracker


@pytest.fixture
def run_counts_file(plugin_environ):
    return RunCountsFile.for_session(plugin_environ, "a-session")


def _raise_os_error(*_):
    raise OSError


def test_reads_what_was_written_for_the_same_session(run_counts_file):
    run_counts_file.write(RunCountTracker({"code-review": 2}))

    assert run_counts_file.read() == RunCountTracker({"code-review": 2})


def test_sessions_keep_separate_counts(run_counts_file, plugin_environ):
    run_counts_file.write(RunCountTracker({"code-review": 1}))

    assert RunCountsFile.for_session(plugin_environ, "another-session").read() == RunCountTracker()


def test_an_interrupted_write_keeps_the_previous_counts(run_counts_file, monkeypatch):
    run_counts_file.write(RunCountTracker({"code-review": 1}))
    monkeypatch.setattr(os, "replace", _raise_os_error)

    with pytest.raises(OSError):
        run_counts_file.write(RunCountTracker({"code-review": 2}))

    assert run_counts_file.read() == RunCountTracker({"code-review": 1})


def test_an_interrupted_write_leaves_no_temporary_file(run_counts_file, monkeypatch):
    run_counts_file.write(RunCountTracker({"code-review": 1}))
    monkeypatch.setattr(os, "replace", _raise_os_error)

    with pytest.raises(OSError):
        run_counts_file.write(RunCountTracker({"code-review": 2}))

    assert list(run_counts_file.path.parent.iterdir()) == [run_counts_file.path]
