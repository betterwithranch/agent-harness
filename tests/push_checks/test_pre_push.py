import pytest
from pre_push import publishes

SHA = "1" * 40
ZEROS = "0" * 40


@pytest.mark.parametrize(
    ("local_ref", "local_sha", "expected"),
    [
        ("refs/heads/main", SHA, True),
        ("HEAD@{1 day ago}", SHA, True),
        ("(delete)", ZEROS, False),
    ],
)
def test_only_a_deletion_sends_nothing(local_ref, local_sha, expected):
    line = f"{local_ref} {local_sha} refs/heads/main {ZEROS}\n".encode()

    assert publishes(line) is expected


def test_a_blank_character_in_a_ref_name_does_not_split_it():
    name = "refs/heads/a\u00a0b"

    assert publishes(f"{name} {SHA} {name} {ZEROS}\n".encode())
