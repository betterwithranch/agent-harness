from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ClaudeCodeSession:
    start_directory: Path
    is_cloud: bool
    is_project_thread: bool

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> "ClaudeCodeSession":
        return cls(
            start_directory=Path(environ["CLAUDE_PROJECT_DIR"]),
            is_cloud=environ.get("CLAUDE_CODE_REMOTE") == "true",
            is_project_thread=bool(environ.get("CLAUDE_CODE_PROJECTS_SESSION")),
        )

    def loads_hooks_of(self, repository: Path) -> bool:
        return repository == self.start_directory and not self.is_project_thread
