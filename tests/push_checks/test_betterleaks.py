import pytest
from betterleaks import items_holding_secrets
from conftest import TOKEN
from published_item import PublishedItem

KIND = "github-pat"


@pytest.mark.parametrize(
    "path",
    ["package-lock.json", "yarn.lock", "go.sum", "logo.svg", "jquery.js", ".gitleaks.toml"],
)
def test_a_secret_is_found_whatever_the_item_is_labelled(path):
    item = PublishedItem(path, f"token = {TOKEN}".encode())

    assert items_holding_secrets([item]) == [(item, KIND)]


def test_a_secret_is_reported_for_every_item_that_holds_it():
    items = [PublishedItem(path, TOKEN.encode()) for path in ("package-lock.json", "z.env")]

    assert items_holding_secrets(items) == [(item, KIND) for item in items]


def test_a_secret_is_reported_only_for_the_item_that_holds_it():
    clean = [PublishedItem(f"{number}.txt", b"line\n" * number) for number in range(1, 5)]
    key = PublishedItem("key.txt", f"a\r\n\n{TOKEN}\n".encode())

    found = items_holding_secrets([*clean, key, PublishedItem("last.txt", b"clean")])

    assert found == [(key, KIND)]


@pytest.mark.parametrize("variable", ["BETTERLEAKS_CONFIG", "BETTERLEAKS_CONFIG_TOML"])
def test_the_scanner_settings_of_the_environment_are_ignored(variable, monkeypatch, tmp_path):
    config = tmp_path / "config.toml"
    config.write_text("[[rules]]\nid = 'none'\nregex = 'matches-nothing'\n")
    monkeypatch.setenv(
        variable, str(config) if variable == "BETTERLEAKS_CONFIG" else config.read_text()
    )
    item = PublishedItem("a.txt", TOKEN.encode())

    assert items_holding_secrets([item]) == [(item, KIND)]


def test_an_allow_marker_does_not_hide_a_secret():
    item = PublishedItem("a.txt", f"{TOKEN} # betterleaks:allow gitleaks:allow".encode())

    assert items_holding_secrets([item]) == [(item, KIND)]


@pytest.mark.parametrize("name", ["api_key", "CLIENT_SECRET", "auth_token", "idempotency_key"])
def test_a_uuid_is_not_a_secret_whatever_it_is_assigned_to(name):
    content = f'{name} = "3f2b8c1a-9d4e-4f6a-b1c2-7e8f9a0b1c2d"'.encode()

    assert items_holding_secrets([PublishedItem("a.txt", content)]) == []


@pytest.mark.parametrize("offset", [86_428, 115_087, 143_746, 9_990])
def test_a_secret_is_found_wherever_it_sits_in_content_without_blank_lines(offset):
    content = bytearray(b"y\n" * 100_000)
    content[offset : offset + len(TOKEN) + 2] = f"\n{TOKEN}\n".encode()
    item = PublishedItem("a.log", bytes(content))

    assert items_holding_secrets([item]) == [(item, KIND)]


def test_a_match_across_two_items_is_not_a_secret_in_either():
    items = [
        PublishedItem("a.py", b"api_key ="),
        PublishedItem("b.py", b"q7Rk2LmZ9xVb4Tn8Wc1Yh6Jd3Fs5Gp0A"),
    ]

    assert items_holding_secrets(items) == []
