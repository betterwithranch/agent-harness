import json

import pytest
from conftest import ACCOUNT, EMAIL, SESSION
from private_data import PrivateData
from published_item import PublishedItem


@pytest.fixture
def private():
    return PrivateData.from_environ(
        {
            "CLAUDE_CODE_USER_EMAIL": EMAIL,
            "CLAUDE_CODE_ACCOUNT_UUID": ACCOUNT,
            "CLAUDE_PLUGIN_OPTION_PRIVATE_VALUES": "nothing, Acme Widgets",
        }
    )


@pytest.mark.parametrize(
    ("content", "kinds"),
    [
        (EMAIL.upper().encode(), ["account email"]),
        (EMAIL.encode("utf-16"), ["account email"]),
        (EMAIL.encode("utf-16-le"), ["account email"]),
        (f"id={ACCOUNT}".encode(), ["account ID"]),
        (b"for acme widgets", ["value listed in private_values"]),
        (json.dumps({"type": "user", "sessionId": SESSION}).encode(), ["session transcript"]),
        (
            json.dumps({"type": "user", "sessionId": SESSION}).encode("utf-16"),
            ["session transcript"],
        ),
        (json.dumps({"type": "user", "session_id": "abc"}).encode(), []),
        (b"test@myaccount.invalid", []),
    ],
)
def test_names_what_the_content_holds(private, content, kinds):
    assert private.kinds_in(PublishedItem("a.txt", content, "a.txt")) == kinds


def test_a_history_that_an_eval_replays_is_not_a_transcript(private):
    transcript = json.dumps({"type": "user", "sessionId": SESSION}).encode()
    item = PublishedItem("history", transcript, "evals/a/history.jsonl")

    assert private.kinds_in(item) == []
