import json
import os
import subprocess

import pytest

import report_repository_facts


@pytest.fixture
def repository(tmp_path, monkeypatch):
    for name in list(os.environ):
        if name.startswith("GIT_CONFIG"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q"], check=True)
    (tmp_path / ".gitignore").write_text(".env\nuncopied.json\n")
    (tmp_path / ".worktreeinclude").write_text(".env\n")
    (tmp_path / ".env").touch()
    (tmp_path / "uncopied.json").touch()
    settings_directory = tmp_path / "service" / ".claude"
    settings_directory.mkdir(parents=True)
    (settings_directory / "settings.json").write_text(json.dumps({"hooks": {"Stop": []}}))
    return tmp_path


def test_reports_the_facts_of_a_repository(repository, capsys):
    assert report_repository_facts.main() == 0

    assert json.loads(capsys.readouterr().out) == {
        "git_push_hooks": {
            "turned_on": [],
            "turned_off": [],
            "blocks": None,
            "output": "",
            "asks_for_reviews": False,
        },
        "declared_hooks": {"service/.claude/settings.json": ["Stop"]},
        "uncopied_ignored_paths": ["uncopied.json"],
    }
