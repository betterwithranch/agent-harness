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
        (b"test@myaccount.invalid", []),
    ],
)
def test_reports_the_kinds_of_private_data_in_an_item(private, content, kinds):
    assert private.kinds_in(PublishedItem("a.txt", content)) == kinds
