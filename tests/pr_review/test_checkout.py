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
def test_https_scp_and_ssh_urls_give_the_lowercased_full_name(url):
    assert Checkout.full_name_of(url) == "octo/app"
