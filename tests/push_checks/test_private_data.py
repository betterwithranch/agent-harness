import pytest
from conftest import CUSTOMER, EMAIL
from private_data import PrivateData
from published_item import PublishedItem


@pytest.fixture
def private():
    return PrivateData.from_environ(
        {
            "CLAUDE_CODE_USER_EMAIL": EMAIL,
            "AGENT_HARNESS_PRIVATE_VALUES": f"nothing, {CUSTOMER}",
        }
    )


@pytest.mark.parametrize(
    ("content", "kinds"),
    [
        (EMAIL.upper().encode(), ["account email"]),
        (EMAIL.encode("utf-16"), ["account email"]),
        (EMAIL.encode("utf-16-le"), ["account email"]),
        (f"for {CUSTOMER}".encode(), ["value listed in AGENT_HARNESS_PRIVATE_VALUES"]),
        (b"test@myaccount.invalid", []),
    ],
)
def test_names_what_the_content_holds(private, content, kinds):
    assert private.kinds_in(PublishedItem("a.txt", content)) == kinds
