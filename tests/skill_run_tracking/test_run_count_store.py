import os
from unittest.mock import Mock

import pytest

from skill_run_tracking.run_count_store import RunCountStore


@pytest.fixture
def run_count_store(plugin_data_directory, session_id):
    return RunCountStore.for_session(os.environ, session_id)


@pytest.fixture
def interrupted_replace(monkeypatch):
    monkeypatch.setattr(os, "replace", Mock(side_effect=OSError))


def test_reads_what_was_written_for_the_same_session(run_count_store):
    run_count_store.write({"code-review": 2})

    assert run_count_store.read() == {"code-review": 2}


def test_sessions_keep_separate_counts(run_count_store):
    run_count_store.write({"code-review": 1})

    assert RunCountStore.for_session(os.environ, "another-session").read() == {}


def test_an_interrupted_write_keeps_the_previous_counts(run_count_store, interrupted_replace):
    run_count_store.write({"code-review": 1})

    with pytest.raises(OSError):
        run_count_store.write({"code-review": 2})

    assert run_count_store.read() == {"code-review": 1}


def test_an_interrupted_write_leaves_no_temporary_file(run_count_store, interrupted_replace):
    run_count_store.write({"code-review": 1})

    with pytest.raises(OSError):
        run_count_store.write({"code-review": 2})

    assert list(run_count_store.path.parent.iterdir()) == [run_count_store.path]
