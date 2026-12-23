import pytest

from private_data import compose_private_data_notice, find_private_data

ACCOUNT_EMAIL = "someone@example.invalid"
# Assembled here so that this file doesn't trip the check itself.
GITHUB_TOKEN = "ghp_" + "a" * 36
OLD_STYLE_OPENAI_KEY = "sk-" + "a" * 48
PEM_PRIVATE_KEY = "-----BEGIN " + "PRIVATE KEY-----\n" + "A" * 64
ENCRYPTED_PEM_PRIVATE_KEY = (
    "-----BEGIN " + "RSA PRIVATE KEY-----\nProc-Type: 4,ENCRYPTED\nDEK-Info: AES-128-CBC,0A\n\n"
) + "A" * 64
PGP_PRIVATE_KEY = "-----BEGIN " + "PGP PRIVATE KEY BLOCK-----\n\n" + "A" * 64


@pytest.mark.parametrize(
    ("content", "kind"),
    [
        (ACCOUNT_EMAIL.upper(), "account email"),
        ("token:\\n" + GITHUB_TOKEN, "API or private key"),
        (OLD_STYLE_OPENAI_KEY, "API or private key"),
        (PEM_PRIVATE_KEY, "API or private key"),
        (ENCRYPTED_PEM_PRIVATE_KEY, "API or private key"),
        (PGP_PRIVATE_KEY, "API or private key"),
    ],
)
def test_names_the_kind_and_place_of_private_data(content, kind):
    findings = find_private_data([("notes.txt", content.encode())], ACCOUNT_EMAIL)

    assert findings == (f"{kind} in notes.txt",)


def test_does_not_repeat_a_private_file_name():
    named_content = (f"{ACCOUNT_EMAIL}.txt", ACCOUNT_EMAIL.encode())

    findings = find_private_data([named_content], ACCOUNT_EMAIL)

    assert findings == ("account email in a file with a private name",)


@pytest.mark.parametrize("account_email", [None, ""])
def test_finds_no_email_when_the_account_email_is_unknown(account_email):
    assert find_private_data([("notes.txt", ACCOUNT_EMAIL.encode())], account_email) == ()


def test_composes_a_notice_listing_each_finding():
    notice = compose_private_data_notice(("account email in notes.txt",))

    assert notice.split("\n")[:2] == [
        "Push blocked: it would publish private data.",
        "- account email in notes.txt",
    ]
