from checkout import write_checkout_with_hooks

from hook_discovery import SessionRepositories


def test_finds_the_repositories_inside_the_start_directory(workspace):
    app = write_checkout_with_hooks(workspace / "app")
    web = write_checkout_with_hooks(workspace / "web")

    assert SessionRepositories.from_start_directory(workspace) == SessionRepositories((app, web))


def test_takes_a_start_directory_that_is_a_repository(workspace):
    app = write_checkout_with_hooks(workspace / "app")

    assert SessionRepositories.from_start_directory(app) == SessionRepositories((app,))
