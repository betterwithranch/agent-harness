import pytest
from conftest import CUSTOMER, TOKEN
from data_scan import DataScan, block_message
from private_data import PrivateData
from published_item import PublishedItem


@pytest.fixture
def scan():
    values = f"nothing, {CUSTOMER}"
    return DataScan(PrivateData.from_environ({"AGENT_HARNESS_PRIVATE_VALUES": values}))


def test_names_keys_and_private_values_without_repeating_them(scan):
    items = [PublishedItem("a.txt", TOKEN.encode()), PublishedItem("b.txt", CUSTOMER.encode())]

    assert scan.redacted_findings(items) == [
        "- value you listed as private in b.txt",
        "- API or private key (github-pat) in a.txt",
    ]


@pytest.mark.parametrize(
    ("secret", "kind"),
    [
        (CUSTOMER, "value you listed as private"),
        (TOKEN, "API or private key (github-pat)"),
    ],
)
def test_a_private_file_name_is_not_repeated(secret, kind, scan):
    name = f"{secret}.txt"
    item = PublishedItem(f"the name of {name}", name.encode())

    assert scan.redacted_findings([item]) == [f"- {kind} in a file with a private name"]


def test_the_findings_past_the_listed_ones_are_counted():
    found = [f"- finding {number}" for number in range(25)]

    assert block_message(found).split("\n") == [
        "Push blocked: it would publish private data.",
        *found[:20],
        "- and 5 more",
        "Rewrite the commits to remove it: a later deletion still publishes it.",
        "Don't work around this check. If it is a false alarm, tell the user.",
    ]
