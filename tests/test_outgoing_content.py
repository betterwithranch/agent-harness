from outgoing_content import (
    compose_outgoing_commands,
    parse_added_lines,
    parse_file_names,
    parse_messages,
    parse_pushed_object_ids,
)

PUSHED_ID = "a" * 40
REMOTE_BRANCH_ID = "b" * 40
DELETED_BRANCH_ID = "c" * 40
NO_OBJECT_ID = "0" * 40


def test_parses_the_ids_being_pushed_and_skips_deleted_refs():
    pre_push_input = (
        f"HEAD@{{1 day ago}} {PUSHED_ID} refs/heads/main {REMOTE_BRANCH_ID}\n"
        f"(delete) {NO_OBJECT_ID} refs/heads/old {DELETED_BRANCH_ID}\n"
    )

    assert parse_pushed_object_ids(pre_push_input) == (PUSHED_ID,)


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


def test_reads_the_name_of_each_new_file():
    assert list(parse_file_names(b"\na.txt\x00b c.txt\x00")) == [
        ("a.txt", b"a.txt"),
        ("b c.txt", b"b c.txt"),
    ]
