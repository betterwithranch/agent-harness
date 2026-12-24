import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from repository_audit import declared_hooks


@pytest.mark.parametrize(
    ("settings", "declared"),
    [
        ({"hooks": {"Stop": []}}, {".claude/settings.json": ["Stop"]}),
        ({"permissions": {}}, {}),
    ],
)
def test_lists_only_the_settings_files_that_declare_hooks(
    tmp_path: Path, monkeypatch, settings, declared
):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(settings))
    monkeypatch.setattr(
        declared_hooks, "list_git_output_lines", Mock(return_value=[".claude/settings.json"])
    )

    assert declared_hooks.find_declared_hooks(tmp_path) == declared
