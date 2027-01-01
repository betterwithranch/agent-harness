import json

from managed_settings import ManagedSettings


def test_creates_the_file(tmp_path):
    path = tmp_path / "claude-code" / "managed-settings.json"

    ManagedSettings(path).add_environment_variables({"ADDED": "1"})

    assert json.loads(path.read_text()) == {"env": {"ADDED": "1"}}


def test_leaves_the_file_readable_only_by_its_owner(tmp_path):
    path = tmp_path / "managed-settings.json"
    path.write_text("{}")
    path.chmod(0o644)

    ManagedSettings(path).add_environment_variables({"ADDED": "1"})

    assert path.stat().st_mode & 0o777 == 0o600


def test_keeps_existing_settings(tmp_path):
    path = tmp_path / "managed-settings.json"
    path.write_text(json.dumps({"model": "sonnet", "env": {"EXISTING": "1"}}))

    ManagedSettings(path).add_environment_variables({"ADDED": "1"})

    assert json.loads(path.read_text()) == {
        "model": "sonnet",
        "env": {"EXISTING": "1", "ADDED": "1"},
    }
