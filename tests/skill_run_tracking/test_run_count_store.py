import os

import pytest

from skill_run_tracking import RunCountStore, RunCountTracker


@pytest.fixture
def run_count_store(plugin_environ):
    return RunCountStore.for_session(plugin_environ, "a-session")


def _raise_os_error(*_):
    raise OSError


def test_reads_what_was_written_for_the_same_session(run_count_store):
    run_count_store.write(RunCountTracker({"code-review": 2}))

    assert run_count_store.read() == RunCountTracker({"code-review": 2})


def test_sessions_keep_separate_counts(run_count_store, plugin_environ):
    run_count_store.write(RunCountTracker({"code-review": 1}))

    assert RunCountStore.for_session(plugin_environ, "another-session").read() == RunCountTracker()


def test_an_interrupted_write_keeps_the_previous_counts(run_count_store, monkeypatch):
    run_count_store.write(RunCountTracker({"code-review": 1}))
    monkeypatch.setattr(os, "replace", _raise_os_error)

    with pytest.raises(OSError):
        run_count_store.write(RunCountTracker({"code-review": 2}))

    assert run_count_store.read() == RunCountTracker({"code-review": 1})


def test_an_interrupted_write_leaves_no_temporary_file(run_count_store, monkeypatch):
    run_count_store.write(RunCountTracker({"code-review": 1}))
    monkeypatch.setattr(os, "replace", _raise_os_error)

    with pytest.raises(OSError):
        run_count_store.write(RunCountTracker({"code-review": 2}))

    assert list(run_count_store.path.parent.iterdir()) == [run_count_store.path]
