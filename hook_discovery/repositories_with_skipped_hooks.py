from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RepositoriesWithSkippedHooks:
    paths: tuple[Path, ...] = ()

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> "RepositoriesWithSkippedHooks":
        if environ.get("CLAUDE_CODE_REMOTE") != "true":
            return cls()
        root = Path(environ["CLAUDE_PROJECT_DIR"])
        if _is_checkout(root):
            # Claude Code runs the start repository's hooks itself, except in a project
            # thread, which only this undocumented variable marks.
            in_project_thread = environ.get("CLAUDE_CODE_PROJECTS_SESSION")
            return cls((root,) if in_project_thread else ())
        return cls(tuple(path for path in sorted(root.iterdir()) if _is_checkout(path)))


def _is_checkout(directory: Path) -> bool:
    return (directory / ".git").exists()
