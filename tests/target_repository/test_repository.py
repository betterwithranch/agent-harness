from target_repository.repository import Repository


def test_all_in_finds_the_repositories_inside_the_project_directory(
    project_directory, create_repository
):
    app = create_repository(project_directory / "app")
    web = create_repository(project_directory / "web")

    assert Repository.all_in(project_directory) == [Repository(app), Repository(web)]


def test_all_in_finds_a_project_directory_that_is_a_repository(
    project_directory, create_repository
):
    app = create_repository(project_directory / "app")

    assert Repository.all_in(app) == [Repository(app)]
