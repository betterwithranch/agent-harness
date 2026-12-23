from outgoing_content import (
    compose_outgoing_commands,
    parse_added_lines,
    parse_file_names,
    parse_messages,
    parse_pushed_object_ids,
)

DELETED_REF_ID = "0" * 40


def test_parses_the_ids_being_pushed_and_skips_deleted_refs():
    pre_push_input = (
        f"HEAD@{{1 day ago}} {'a' * 40} refs/heads/main {'b' * 40}\n"
        f"(delete) {DELETED_REF_ID} refs/heads/old {'c' * 40}\n"
    )

    assert parse_pushed_object_ids(pre_push_input) == ("a" * 40,)


def test_reads_only_what_the_remote_does_not_have():
    commands = compose_outgoing_commands("origin", ("a-commit-id",))

    assert [command[-3:] for command in commands] == [
        ["a-commit-id", "--not", "--remotes=origin"]
    ] * 3


def test_reads_the_messages_of_commits_and_tags():
    commit = b"author Someone <someone@example.invalid>\n\nthe message"
    batch_output = b"1111111111 commit %d\n%s\n" % (len(commit), commit)

    assert list(parse_messages(batch_output)) == [("the message of commit 1111111", b"the message")]


def test_reads_the_added_lines_of_each_file():
    patches = (
        b"diff --git a/docs/a b.txt b/docs/a b.txt\n"
        b"--- a/docs/a b.txt\t\n"
        b"+++ b/docs/a b.txt\t\n"
        b"@@ -1 +1,2 @@\n"
        b"-removed\n"
        b"+added\n"
        b"+++ also added\n"
        b"diff --git a/gone.txt b/gone.txt\n"
        b"--- a/gone.txt\n"
        b"+++ /dev/null\n"
        b"@@ -1 +0,0 @@\n"
        b"-removed\n"
    )

    assert list(parse_added_lines(patches)) == [("docs/a b.txt", b"added\n++ also added")]


def test_reads_the_lines_a_merge_adds_beyond_every_parent():
    patches = (
        b"diff --cc notes.txt\n"
        b"--- a/notes.txt\n"
        b"+++ b/notes.txt\n"
        b"@@@ -1,1 -1,1 +1,2 @@@\n"
        b" +from one parent\n"
        b"++added by the merge\n"
    )

    assert list(parse_added_lines(patches)) == [("notes.txt", b"added by the merge")]


def test_reads_the_name_of_each_new_file():
    assert list(parse_file_names(b"\na.txt\x00b c.txt\x00")) == [
        ("a.txt", b"a.txt"),
        ("b c.txt", b"b c.txt"),
    ]
