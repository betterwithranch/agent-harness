from pathlib import Path

from repository_facts.git import list_git_output_lines
from target_repository.hooks import Hooks
from target_repository.repository import Repository


def find_declared_hooks(repository_path: Path) -> dict[str, list[str]]:
    settings_files = list_git_output_lines(
        repository_path,
        *("ls-files", "--cached", "--others", "--exclude-standard"),
        *("--", ":(glob)**/.claude/settings.json"),
    )
    events_by_settings_file = {}
    for settings_file in settings_files:
        declaring_directory = (repository_path / settings_file).parent.parent
        events = list(Hooks.from_repository(Repository(declaring_directory)).groups_by_event)
        if events:
            events_by_settings_file[settings_file] = events
    return events_by_settings_file
