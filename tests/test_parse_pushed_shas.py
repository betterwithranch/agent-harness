from parse_pushed_shas import parse_pushed_shas

PUSHED_SHA = "a" * 40
REMOTE_SHA = "b" * 40
DELETED_REF_SHA = "0" * 40


def test_parses_the_local_sha_of_each_ref():
    ref_lines = [f"refs/heads/a {PUSHED_SHA} refs/heads/a {REMOTE_SHA}\n"]

    assert parse_pushed_shas(ref_lines) == [PUSHED_SHA]


def test_skips_deleted_refs():
    ref_lines = [f"(delete) {DELETED_REF_SHA} refs/heads/a {REMOTE_SHA}\n"]

    assert parse_pushed_shas(ref_lines) == []
