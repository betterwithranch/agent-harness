import json
from pathlib import Path


def create_repository(directory: Path, **commands: str) -> Path:
    hooks = {
        event: [{"hooks": [{"type": "command", "command": command}]}]
        for event, command in commands.items()
    }
    (directory / ".git").mkdir(parents=True)
    (directory / ".claude").mkdir()
    (directory / ".claude" / "settings.json").write_text(json.dumps({"hooks": hooks}))
    return directory
