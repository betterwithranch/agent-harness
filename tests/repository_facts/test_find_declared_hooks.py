from pathlib import Path
from unittest.mock import Mock

import pytest

from repository_facts import find_declared_hooks


@pytest.mark.parametrize(
    ("commands", "declared_events"),
    [({"Stop": "true"}, {".claude/settings.json": ["Stop"]}), ({}, {})],
)
def test_lists_only_the_settings_files_that_declare_hooks(
    tmp_path: Path, monkeypatch, create_repository, commands, declared_events
):
    repository = create_repository(tmp_path, **commands)
    monkeypatch.setattr(
        find_declared_hooks, "list_git_output_lines", Mock(return_value=[".claude/settings.json"])
    )

    assert find_declared_hooks.find_declared_hooks(repository) == declared_events
