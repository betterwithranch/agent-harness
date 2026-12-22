import json

import pytest
from conftest import ACCOUNT, EMAIL, SESSION
from private_data import PrivateData
from published_item import PublishedItem

PRIVATE = PrivateData.from_environ(
    {
        "CLAUDE_CODE_USER_EMAIL": EMAIL,
        "CLAUDE_CODE_ACCOUNT_UUID": ACCOUNT,
        "CLAUDE_PLUGIN_OPTION_PRIVATE_VALUES": "nothing, Acme Widgets",
    }
)
TRANSCRIPT = json.dumps({"type": "user", "sessionId": SESSION})
FIXTURE = json.dumps({"type": "user", "session_id": "abc"})


@pytest.mark.parametrize(
    ("content", "kinds"),
    [
        (EMAIL.upper().encode(), ["account email"]),
        (EMAIL.encode("utf-16"), ["account email"]),
        (EMAIL.encode("utf-16-le"), ["account email"]),
        (f"id={ACCOUNT}".encode(), ["account ID"]),
        (b"for acme widgets", ["value listed in private_values"]),
        (TRANSCRIPT.encode(), ["session transcript"]),
        (TRANSCRIPT.encode("utf-16"), ["session transcript"]),
        (FIXTURE.encode(), []),
        (b"test@myaccount.invalid", []),
    ],
)
def test_names_what_the_content_holds(content, kinds):
    assert PRIVATE.kinds_in(PublishedItem("a.txt", content, "a.txt")) == kinds


def test_a_history_that_an_eval_replays_is_not_a_transcript():
    item = PublishedItem("history", TRANSCRIPT.encode(), "evals/a/history.jsonl")

    assert PRIVATE.kinds_in(item) == []
