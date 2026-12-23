from outgoing_content import (
    compose_outgoing_listing_command,
    parse_outgoing_content,
    parse_pushed_object_ids,
)

DELETED_REF_ID = "0" * 40


def test_parses_the_ids_being_pushed_and_skips_deleted_refs():
    pre_push_input = (
        f"HEAD@{{1 day ago}} {'a' * 40} refs/heads/main {'b' * 40}\n"
        f"(delete) {DELETED_REF_ID} refs/heads/old {'c' * 40}\n"
    )

    assert parse_pushed_object_ids(pre_push_input) == ("a" * 40,)


def test_lists_the_objects_the_remote_does_not_have():
    command = compose_outgoing_listing_command("origin", ("a-commit-id",))

    assert command == ["git", "rev-list", "--objects", "a-commit-id", "--not", "--remotes=origin"]


def test_reads_file_names_contents_and_messages_from_the_batch_output():
    commit = b"author Someone <someone@example.invalid>\n\nthe message"
    batch_output = (
        b"1111111111 commit %d \n%s\n" % (len(commit), commit)
        + b"2222222222 tree 4 docs\n\x00\n\x00\x00\n"
        + b"4444444444 tree 1 \nx\n"
        + b"3333333333 blob 9 docs/a b.txt\nline\nmore\n"
    )

    assert list(parse_outgoing_content(batch_output)) == [
        ("the message of commit 1111111", b"the message"),
        ("the file names in docs", b"\x00\n\x00\x00"),
        ("the file names in the top folder", b"x"),
        ("docs/a b.txt", b"line\nmore"),
    ]
