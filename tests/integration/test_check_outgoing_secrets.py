import io
import subprocess
import sys
from unittest.mock import Mock

import check_outgoing_secrets
from outgoing_push import OutgoingPush

PUSHED_SHA = "a" * 40
DELETED_REF_SHA = "0" * 40
NEW_COMMITS = ["c" * 40]


def compose_ref_lines(*local_shas):
    return "".join(f"refs/heads/a {sha} refs/heads/a {'b' * 40}\n" for sha in local_shas)


def test_passes_a_push_that_only_deletes_refs():
    check = subprocess.run(
        [sys.executable, check_outgoing_secrets.__file__, "origin", "a-url"],
        input=compose_ref_lines(DELETED_REF_SHA),
        text=True,
        check=False,
    )

    assert check.returncode == 0


def test_returns_the_result_of_scanning_the_new_commits(monkeypatch):
    monkeypatch.setattr(OutgoingPush, "find_new_commits", Mock(return_value=NEW_COMMITS))
    find_secrets = Mock(return_value=1)
    monkeypatch.setattr(check_outgoing_secrets, "find_secrets", find_secrets)
    monkeypatch.setattr(sys, "argv", ["hook", "origin", "a-url"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(compose_ref_lines(PUSHED_SHA)))

    assert check_outgoing_secrets.main() == 1
    find_secrets.assert_called_once_with(NEW_COMMITS)
