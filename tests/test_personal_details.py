from unittest.mock import Mock

import pytest

import personal_details

ACCOUNT_EMAIL = "someone@example.invalid"


@pytest.fixture(autouse=True)
def account_email(monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_USER_EMAIL", ACCOUNT_EMAIL)


@pytest.fixture(autouse=True)
def profile_name(monkeypatch):
    monkeypatch.setattr(
        personal_details, "fetch_profile_name", Mock(return_value="Someone Example")
    )


def test_reads_the_account_email_and_the_profile_name():
    assert personal_details.read_personal_details() == {
        "account-email": ACCOUNT_EMAIL,
        "full-name": "Someone Example",
    }


def test_leaves_out_an_unknown_email(monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_USER_EMAIL")

    assert personal_details.read_personal_details() == {"full-name": "Someone Example"}


def test_leaves_out_an_unknown_name(monkeypatch):
    monkeypatch.setattr(personal_details, "fetch_profile_name", Mock(return_value=""))

    assert personal_details.read_personal_details() == {"account-email": ACCOUNT_EMAIL}
