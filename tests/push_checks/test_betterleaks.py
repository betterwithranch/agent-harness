import textwrap

import pytest
from betterleaks import items_holding_secrets
from command_error import CommandError
from conftest import TOKEN, split_to_pass_this_check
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
    line = textwrap.dedent(
        """\
        line
        """
    ).encode()
    clean = [PublishedItem(f"{number}.txt", line * number) for number in range(1, 5)]
    text = textwrap.dedent(
        f"""\
        a

        {TOKEN}
        """
    )
    key = PublishedItem("key.txt", text.encode())

    found = items_holding_secrets([*clean, key, PublishedItem("last.txt", b"clean")])

    assert found == [(key, KIND)]


@pytest.mark.parametrize("variable", ["BETTERLEAKS_CONFIG", "BETTERLEAKS_CONFIG_TOML"])
def test_the_scanner_settings_of_the_environment_are_ignored(variable, monkeypatch, tmp_path):
    config = tmp_path / "config.toml"
    config.write_text(
        textwrap.dedent(
            """\
            [[rules]]
            id = 'none'
            regex = 'matches-nothing'
            """
        )
    )
    monkeypatch.setenv(
        variable, str(config) if variable == "BETTERLEAKS_CONFIG" else config.read_text()
    )
    item = PublishedItem("a.txt", TOKEN.encode())

    assert items_holding_secrets([item]) == [(item, KIND)]


def test_an_allow_marker_does_not_hide_a_secret():
    item = PublishedItem("a.txt", f"{TOKEN} # betterleaks:allow gitleaks:allow".encode())

    assert items_holding_secrets([item]) == [(item, KIND)]


@pytest.mark.parametrize(
    "content",
    [
        'api_key = "{uuid}"',
        'CLIENT_SECRET = "{uuid}"',
        'auth_token = "{uuid}"',
        'idempotency_key = "{uuid}"',
        split_to_pass_this_check("pass", "word={uuid}."),
        split_to_pass_this_check("?pass", "word={uuid}&a=1"),
        split_to_pass_this_check("Set session_", "token={uuid}."),
        'curl -u "{uuid}:{uuid}"',
    ],
)
def test_a_uuid_that_stands_alone_is_not_a_secret(content):
    filled = content.format(uuid="3f2b8c1a-9d4e-4f6a-b1c2-7e8f9a0b1c2d")

    assert items_holding_secrets([PublishedItem("a.txt", filled.encode())]) == []


@pytest.mark.parametrize("offset", [86_428, 115_086, 143_746, 9_990])
def test_a_secret_is_found_wherever_it_sits_in_content_without_blank_lines(offset):
    content = bytearray(b"y\n" * 100_000)
    content[offset : offset + len(TOKEN) + 2] = f"{TOKEN} \n".encode()
    item = PublishedItem("a.log", bytes(content))

    assert items_holding_secrets([item]) == [(item, KIND)]


def test_a_match_across_two_items_is_not_a_secret_in_either():
    items = [
        PublishedItem("a.py", b"api_key ="),
        PublishedItem("b.py", b"q7Rk2LmZ9xVb4Tn8Wc1Yh6Jd3Fs5Gp0A"),
    ]

    assert items_holding_secrets(items) == []


def test_a_scanner_that_is_killed_is_an_error(monkeypatch, tmp_path):
    scanner = tmp_path / "betterleaks"
    scanner.write_text(
        textwrap.dedent(
            """\
            #!/bin/sh
            kill -9 $$
            """
        )
    )
    scanner.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(CommandError, match="exited with status -9"):
        items_holding_secrets([PublishedItem("a.txt", b"fine")])


@pytest.mark.parametrize(
    "content",
    [
        split_to_pass_this_check("pass", "word: Bearer {uuid}"),
        split_to_pass_this_check("pass", "word=urn:uuid:{uuid}"),
    ],
)
def test_a_uuid_is_not_a_secret_after_the_words_that_introduce_it(content):
    filled = content.format(uuid="3F2B8C1A-9D4E-4F6A-B1C2-7E8F9A0B1C2D")

    assert items_holding_secrets([PublishedItem("a.txt", filled.encode())]) == []


@pytest.mark.parametrize("prefix", ["LANGFUSE_SECRET_KEY=sk-lf-", "api_key=prod_"])
def test_a_key_that_contains_a_uuid_is_a_secret(prefix):
    content = split_to_pass_this_check(prefix, "3f2b8c1a-9d4e-4f6a-b1c2-7e8f9a0b1c2d")
    item = PublishedItem("a.env", content.encode())

    assert items_holding_secrets([item]) == [(item, "generic-api-key")]
