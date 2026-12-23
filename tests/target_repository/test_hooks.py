from fake_repository import write_fake_repository

from target_repository import Hook, Hooks, Repository


def test_from_repository_reads_the_session_start_and_stop_hooks(tmp_path):
    app = write_fake_repository(tmp_path / "app", SessionStart="setup", Stop="check")

    assert Hooks.from_repository(Repository(app)) == Hooks([Hook("setup")], [Hook("check")])


def test_a_repository_without_settings_has_no_hooks(tmp_path):
    assert Hooks.from_repository(Repository(tmp_path)) == Hooks([], [])
