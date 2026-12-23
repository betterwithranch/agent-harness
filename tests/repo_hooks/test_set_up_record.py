import pytest

from repo_hooks import SetUpRecord


def test_a_command_is_recorded_for_later_stops(tmp_path):
    SetUpRecord(tmp_path, "a-session", tmp_path / "app").add("uv sync")

    assert SetUpRecord(tmp_path, "a-session", tmp_path / "app").has("uv sync") is True


@pytest.mark.parametrize(("session_id", "name"), [("another", "app"), ("a-session", "other")])
def test_a_record_is_for_one_session_and_repository(tmp_path, session_id, name):
    SetUpRecord(tmp_path, "a-session", tmp_path / "app").add("uv sync")

    assert SetUpRecord(tmp_path, session_id, tmp_path / name).has("uv sync") is False
