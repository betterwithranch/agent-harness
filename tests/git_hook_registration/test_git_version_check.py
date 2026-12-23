import pytest

from git_hook_registration import compose_git_upgrade_notice, is_git_version_below_minimum


@pytest.mark.parametrize(
    ("version", "is_below_minimum"),
    [("1.99.0", True), ("2.53.4", True), ("2.54.0", False), ("3.0.0", False)],
)
def test_compares_the_major_and_minor_version(version, is_below_minimum):
    assert is_git_version_below_minimum(f"git version {version}\n") is is_below_minimum


def test_the_upgrade_notice_names_the_minimum_and_found_versions():
    assert compose_git_upgrade_notice("git version 2.43.0\n") == (
        "Upgrade required: agent-harness needs git 2.54 or later. "
        "Found git version 2.43.0. Upgrade git, then start a new session."
    )
