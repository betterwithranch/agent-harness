import os
from unittest.mock import Mock

import pytest

from skill_run_tracking.skill_run_store import SkillRunStore


@pytest.fixture
def skill_run_store(plugin_data_directory, session_id):
    return SkillRunStore.for_session(os.environ, session_id)


def test_reads_what_was_written_for_the_same_session(skill_run_store):
    skill_run_store.write({"code-review": [["commit-2"]]})

    assert skill_run_store.read() == {"code-review": [["commit-2"]]}


def test_sessions_keep_separate_runs(skill_run_store):
    skill_run_store.write({"code-review": [["commit-1"]]})

    assert SkillRunStore.for_session(os.environ, "another-session").read() == {}


def test_an_interrupted_write_keeps_the_previous_runs(skill_run_store, monkeypatch):
    skill_run_store.write({"code-review": [["commit-1"]]})
    monkeypatch.setattr(os, "replace", Mock(side_effect=OSError))

    with pytest.raises(OSError):
        skill_run_store.write({"code-review": [["commit-2"]]})

    assert skill_run_store.read() == {"code-review": [["commit-1"]]}


def test_an_interrupted_write_leaves_no_temporary_file(skill_run_store, monkeypatch):
    skill_run_store.write({"code-review": [["commit-1"]]})
    monkeypatch.setattr(os, "replace", Mock(side_effect=OSError))

    with pytest.raises(OSError):
        skill_run_store.write({"code-review": [["commit-2"]]})

    assert list(skill_run_store.path.parent.iterdir()) == [skill_run_store.path]
