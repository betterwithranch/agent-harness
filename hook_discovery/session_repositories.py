from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SessionRepositories:
    """The session's repositories whose hooks Claude Code doesn't run itself."""

    paths: tuple[Path, ...] = ()

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> "SessionRepositories":
        if environ.get("CLAUDE_CODE_REMOTE") != "true":
            return cls()
        root = Path(environ["CLAUDE_PROJECT_DIR"])
        if _is_checkout(root):
            # Outside a project thread, Claude Code loads the hooks of the repository it
            # starts in. The variable is not documented.
            return cls((root,) if environ.get("CLAUDE_CODE_PROJECTS_SESSION") else ())
        return cls(tuple(path for path in sorted(root.iterdir()) if _is_checkout(path)))


def _is_checkout(directory: Path) -> bool:
    return (directory / ".git").exists()
