import pytest

from personal_details import find_personal_details


def test_finds_a_detail_in_any_letter_case():
    found_kinds = find_personal_details("by SOMEONE EXAMPLE", {"full name": "Someone Example"})

    assert found_kinds == ("full name",)


@pytest.mark.parametrize("text", ["by Someone", ""])
def test_finds_nothing_without_the_whole_value(text):
    assert find_personal_details(text, {"full name": "Someone Example"}) == ()


def test_finds_nothing_for_an_unknown_value():
    assert find_personal_details("any text", {"account email": ""}) == ()
