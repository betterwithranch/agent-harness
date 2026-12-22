import pytest
from checkout import Checkout


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/Octo/App.git",
        "git@github.com:octo/app.git",
        "ssh://git@github.com/octo/app/",
    ],
)
def test_every_url_form_gives_the_full_name(url):
    assert Checkout.full_name_of(url) == "octo/app"
