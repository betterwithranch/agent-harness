import pytest
from conftest import CUSTOMER, TOKEN
from data_scan import DataScan, block_message
from private_data import PrivateData
from published_item import PublishedItem


@pytest.fixture
def scan():
    return DataScan(PrivateData.from_environ({"AGENT_HARNESS_PRIVATE_VALUES": CUSTOMER}))


def file(path, content):
    return PublishedItem(path, content)


def test_names_keys_and_private_values_without_repeating_them(scan):
    items = [file("a.txt", TOKEN.encode()), file("b.txt", CUSTOMER.encode())]

    assert scan.findings(items) == [
        "- value listed in AGENT_HARNESS_PRIVATE_VALUES in b.txt",
        "- API or private key (github-pat) in a.txt",
    ]


@pytest.mark.parametrize(
    "path",
    ["package-lock.json", "yarn.lock", "go.sum", "logo.svg", "jquery.js", ".gitleaks.toml"],
)
def test_a_key_is_found_whatever_the_file_is_called(path, scan):
    assert scan.findings([file(path, f"token = {TOKEN}".encode())])


def test_a_key_is_reported_at_every_path_that_holds_it(scan):
    items = [file("package-lock.json", TOKEN.encode()), file("z.env", TOKEN.encode())]

    assert [line.split()[-1] for line in scan.findings(items)] == ["package-lock.json", "z.env"]


@pytest.mark.parametrize("encoding", ["utf-16", "utf-16-le", "utf-16-be"])
def test_a_key_in_a_wide_encoding_is_found(encoding, scan):
    assert scan.findings([file("a.txt", f"token = {TOKEN}".encode(encoding))])


@pytest.mark.parametrize("variable", ["BETTERLEAKS_CONFIG", "BETTERLEAKS_CONFIG_TOML"])
def test_the_scanner_settings_of_the_environment_are_ignored(variable, monkeypatch, tmp_path, scan):
    config = tmp_path / "config.toml"
    config.write_text("[[rules]]\nid = 'none'\nregex = 'matches-nothing'\n")
    monkeypatch.setenv(
        variable, str(config) if variable == "BETTERLEAKS_CONFIG" else config.read_text()
    )

    assert scan.findings([file("a.txt", TOKEN.encode())])


def test_an_allow_marker_does_not_hide_a_key(scan):
    content = f"{TOKEN} # betterleaks:allow gitleaks:allow".encode()

    assert scan.findings([file("a.txt", content)])


@pytest.mark.parametrize(
    ("secret", "kind"),
    [
        (CUSTOMER, "value listed in AGENT_HARNESS_PRIVATE_VALUES"),
        (TOKEN, "API or private key (github-pat)"),
    ],
)
def test_a_private_file_name_is_not_repeated(secret, kind, scan):
    name = f"{secret}.txt"
    item = PublishedItem(f"the name of {name}", name.encode())

    assert scan.findings([item]) == [f"- {kind} in a file with a private name"]


def test_clean_items_have_no_findings(scan):
    assert scan.findings([file("a.txt", b"hello")]) == []


def test_the_findings_past_the_listed_ones_are_counted():
    assert "- and 5 more" in block_message([f"- finding {number}" for number in range(25)])
