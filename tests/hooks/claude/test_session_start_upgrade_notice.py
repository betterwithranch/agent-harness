import pytest

from hooks.claude.session_start_upgrade_notice import SessionStartUpgradeNotice


@pytest.fixture
def upgrade_notice(plugin_environ):
    return SessionStartUpgradeNotice(plugin_environ, "a-session")


def test_reads_the_recorded_message(upgrade_notice):
    upgrade_notice.record("A message.")

    assert upgrade_notice.read() == "A message."


def test_a_withdrawn_notice_has_no_message(upgrade_notice):
    upgrade_notice.record("A message.")

    upgrade_notice.withdraw()

    assert upgrade_notice.read() is None


def test_another_session_has_no_message(upgrade_notice, plugin_environ):
    upgrade_notice.record("A message.")

    assert SessionStartUpgradeNotice(plugin_environ, "another-session").read() is None
