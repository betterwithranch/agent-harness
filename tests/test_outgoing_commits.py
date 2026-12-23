from outgoing_commits import (
    compose_outgoing_log_command,
    parse_pushed_commit_ids,
    remove_unpublished_lines,
)

PUSHED_ID = "a" * 40
REMOTE_BRANCH_ID = "b" * 40
DELETED_BRANCH_ID = "c" * 40
NO_COMMIT_ID = "0" * 40


def test_parses_the_ids_being_pushed_and_skips_deleted_refs():
    pre_push_input = (
        f"HEAD@{{1 day ago}} {PUSHED_ID} refs/heads/main {REMOTE_BRANCH_ID}\n"
        f"(delete) {NO_COMMIT_ID} refs/heads/old {DELETED_BRANCH_ID}\n"
    )

    assert parse_pushed_commit_ids(pre_push_input) == (PUSHED_ID,)


def test_logs_the_commits_the_remote_does_not_have():
    command = compose_outgoing_log_command("origin", (PUSHED_ID,))

    assert command[-3:] == [PUSHED_ID, "--not", "--remotes=origin"]


def test_removes_removed_lines_and_hunk_headers():
    log = "    - a message bullet\n+++ b/a.txt\n@@ -1 +1 @@ context\n-removed\n+added"

    assert remove_unpublished_lines(log) == "    - a message bullet\n+++ b/a.txt\n+added"
