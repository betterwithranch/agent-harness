import pytest

from review_gate.git import Git


@pytest.fixture
def git_printing(monkeypatch, create_fake_git):
    def create(version_output):
        monkeypatch.setenv("PATH", str(create_fake_git(version_output)))
        return Git()

    return create


@pytest.mark.parametrize(
    ("version_output", "version"),
    [
        ("git version 2.43.0", (2, 43, 0)),
        ("git version 2.39.5 (Apple Git-154)", (2, 39, 5)),
        ("git version 2.54.0.windows.1", (2, 54, 0)),
        ("unexpected", None),
    ],
)
def test_reads_the_version_git_prints(git_printing, version_output, version):
    assert git_printing(version_output).version == version


def test_a_missing_git_has_no_version(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path))

    assert Git().version is None


@pytest.mark.parametrize(
    ("version_output", "expected"),
    [
        ("git version 2.53.4", False),
        ("git version 2.54.0", True),
        ("git version 3.0.0", True),
        ("unexpected", False),
    ],
)
def test_config_hooks_need_git_2_54(git_printing, version_output, expected):
    assert git_printing(version_output).supports_config_hooks is expected


@pytest.mark.parametrize(
    ("version_output", "found"),
    [("git version 2.43.0", "git 2.43.0"), ("unexpected", "no readable git version")],
)
def test_the_upgrade_message_names_what_was_found(git_printing, version_output, found):
    message = git_printing(version_output).upgrade_required_message

    assert message.startswith("Upgrade required: ")
    assert f"Found {found}." in message
