from create_repository import create_repository

from target_repository.hook import Hook
from target_repository.hooks import Hooks
from target_repository.repository import Repository


def test_for_event_gives_the_hooks_of_that_event(tmp_path):
    app = create_repository(tmp_path / "app", SessionStart="setup", Stop="check")

    assert Hooks.from_repository(Repository(app)).for_event("Stop") == [Hook("check")]


def test_a_repository_without_settings_has_no_hooks(tmp_path):
    assert Hooks.from_repository(Repository(tmp_path)).for_event("Stop") == []
