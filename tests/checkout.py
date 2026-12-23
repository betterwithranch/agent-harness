import json
from pathlib import Path


def write_checkout(directory: Path, **commands: str) -> Path:
    """A checkout whose settings declare one command hook for each event named."""
    hooks = {
        event: [{"hooks": [{"type": "command", "command": command}]}]
        for event, command in commands.items()
    }
    (directory / ".git").mkdir(parents=True)
    (directory / ".claude").mkdir()
    (directory / ".claude" / "settings.json").write_text(json.dumps({"hooks": hooks}))
    return directory
