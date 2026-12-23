from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from repo_hooks.repository import Repository


@dataclass(frozen=True)
class SessionRepositories:
    """The session's repositories whose hooks Claude Code doesn't run itself."""

    repositories: tuple[Repository, ...] = ()

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> "SessionRepositories":
        if environ.get("CLAUDE_CODE_REMOTE") != "true":
            return cls()
        root = Path(environ["CLAUDE_PROJECT_DIR"])
        if _is_checkout(root):
            # Outside a project thread, Claude Code loads the hooks of the repository it
            # starts in. The variable is not documented.
            in_thread = environ.get("CLAUDE_CODE_PROJECTS_SESSION")
            return cls((Repository(root),) if in_thread else ())
        return cls(tuple(Repository(p) for p in sorted(root.iterdir()) if _is_checkout(p)))


def _is_checkout(directory: Path) -> bool:
    return (directory / ".git").exists()
