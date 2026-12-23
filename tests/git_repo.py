import json
import subprocess
from pathlib import Path


class GitRepo:
    """A clone-like repository: what `commit_settings` commits is its default branch."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.mkdir(parents=True)
        self.git("init", "--quiet")

    def git(self, *arguments: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(
            ["git", "-C", str(self.path), *identity, *arguments], check=True, capture_output=True
        )

    def write(self, name: str, text: str) -> None:
        file = self.path / name
        file.parent.mkdir(exist_ok=True)
        file.write_text(text)

    def commit_hooks(self, **commands: str) -> None:
        """Commit settings that run one command for each named event."""
        hooks = {
            event: [{"hooks": [{"type": "command", "command": command}]}]
            for event, command in commands.items()
        }
        self.commit_settings({"hooks": hooks})

    def commit_settings(self, settings: dict) -> None:
        self.write(".claude/settings.json", json.dumps(settings))
        self.git("add", "--all")
        self.git("commit", "--quiet", "--message", "settings")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
