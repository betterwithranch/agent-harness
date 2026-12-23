import json
from pathlib import Path


def write_fake_repository(directory: Path, **commands_by_event: str) -> Path:
    groups_by_event = {
        event: [{"hooks": [{"type": "command", "command": command}]}]
        for event, command in commands_by_event.items()
    }
    (directory / ".git").mkdir(parents=True)
    (directory / ".claude").mkdir()
    (directory / ".claude" / "settings.json").write_text(json.dumps({"hooks": groups_by_event}))
    return directory
