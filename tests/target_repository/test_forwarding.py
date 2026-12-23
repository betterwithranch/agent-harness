from create_repository import create_repository

from target_repository import forward_event


def test_forward_event_gives_the_block_reason_of_each_blocking_repository(project_directory):
    app = create_repository(project_directory / "app", Stop="echo lint >&2; exit 2")
    create_repository(project_directory / "clean", Stop="true")
    web = create_repository(project_directory / "web", Stop="echo types >&2; exit 2")

    assert forward_event(project_directory, "Stop", stdin="") == [
        f"[{app}] `echo lint >&2; exit 2`:\nlint",
        f"[{web}] `echo types >&2; exit 2`:\ntypes",
    ]


def test_forward_event_runs_only_the_hooks_of_that_event(project_directory):
    app = create_repository(
        project_directory / "app", SessionStart="echo start >> log", Stop="echo stop >> log"
    )

    forward_event(project_directory, "Stop", stdin="")

    assert (app / "log").read_text() == "stop\n"


def test_forward_event_gives_each_hook_the_same_stdin(project_directory):
    app = create_repository(project_directory / "app", Stop="cat > received")

    forward_event(project_directory, "Stop", stdin="input")

    assert (app / "received").read_text() == "input"


def test_forward_event_blocks_on_an_exit_2_that_says_nothing(project_directory):
    app = create_repository(project_directory / "app", Stop="exit 2")

    assert forward_event(project_directory, "Stop", stdin="") == [f"[{app}] `exit 2`:\n"]
