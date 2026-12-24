import pytest
from github_name import repository_name


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/Octo/App.git",
        "https://user:secret@github.com/Octo/App",
        "git@github.com:Octo/App.git",
        "ssh://git@github.com:22/Octo/App/",
    ],
)
def test_repository_name_ignores_url_form_credentials_and_case(url):
    assert repository_name(url, "github.com") == "octo/app"


@pytest.mark.parametrize(
    "url",
    [
        "https://heroku:secret@git.heroku.com/app.git",
        "https://example.com/octo/app.git",
        "https://example.com/github.com/octo/app.git",
        "/srv/git/octo/app.git",
        "origin",
        "git@github-work:octo/app.git",
    ],
)
def test_a_url_that_names_no_repository_on_the_host_has_no_name(url):
    assert repository_name(url, "github.com") is None
