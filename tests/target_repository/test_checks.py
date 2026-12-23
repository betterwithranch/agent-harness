from create_repository import create_repository

from target_repository import run_checks


def test_run_checks_gives_the_failure_of_each_failing_repository(project_directory):
    app = create_repository(project_directory / "app", Stop="echo lint >&2; exit 2")
    create_repository(project_directory / "clean", Stop="true")
    web = create_repository(project_directory / "web", Stop="echo types >&2; exit 2")

    assert run_checks(project_directory, session_start_stdin="", stop_stdin="") == [
        f"[{app}] `echo lint >&2; exit 2`:\nlint",
        f"[{web}] `echo types >&2; exit 2`:\ntypes",
    ]


def test_run_checks_fails_a_hook_that_exits_2_and_says_nothing(project_directory):
    app = create_repository(project_directory / "app", Stop="exit 2")

    assert run_checks(project_directory, session_start_stdin="", stop_stdin="") == [
        f"[{app}] `exit 2`:\n"
    ]


def test_run_checks_gives_each_hook_the_stdin_of_its_event(project_directory):
    app = create_repository(
        project_directory / "app", SessionStart="cat > started", Stop="cat > stopped"
    )

    run_checks(project_directory, session_start_stdin="start", stop_stdin="stop")

    assert [(app / "started").read_text(), (app / "stopped").read_text()] == ["start", "stop"]


def test_run_checks_gives_the_failure_of_a_failing_session_start(project_directory):
    app = create_repository(
        project_directory / "app", SessionStart="echo setup >&2; exit 1", Stop="true"
    )

    assert run_checks(project_directory, session_start_stdin="", stop_stdin="") == [
        f"[{app}] `echo setup >&2; exit 1`:\nsetup"
    ]


def test_run_checks_runs_session_start_before_stop(project_directory):
    app = create_repository(
        project_directory / "app", SessionStart="echo start >> log", Stop="echo stop >> log"
    )

    run_checks(project_directory, session_start_stdin="", stop_stdin="")

    assert (app / "log").read_text() == "start\nstop\n"


def test_run_checks_leaves_a_repository_without_stop_hooks_alone(project_directory):
    app = create_repository(project_directory / "app", SessionStart="echo start >> log")

    run_checks(project_directory, session_start_stdin="", stop_stdin="")

    assert (app / "log").exists() is False
