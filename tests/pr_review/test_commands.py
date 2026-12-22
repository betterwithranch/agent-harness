import pytest
from commands import Command
from errors import DiffError


def test_a_failed_commands_error_has_no_url_credentials():
    with pytest.raises(DiffError) as error:
        Command("git")("ls-remote", "https://user:secret@127.0.0.1:1/octo/app")

    assert "secret" not in str(error.value)
    assert "https://127.0.0.1:1/octo/app" in str(error.value)
