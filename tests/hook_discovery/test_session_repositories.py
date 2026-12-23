from fake_repository import write_fake_repository

from hook_discovery import SessionRepositories


def test_finds_the_repositories_inside_the_start_directory(start_directory):
    app = write_fake_repository(start_directory / "app")
    web = write_fake_repository(start_directory / "web")

    assert SessionRepositories.from_start_directory(start_directory) == SessionRepositories(
        (app, web)
    )


def test_finds_a_start_directory_that_is_a_repository(start_directory):
    app = write_fake_repository(start_directory / "app")

    assert SessionRepositories.from_start_directory(app) == SessionRepositories((app,))
