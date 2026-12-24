from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Repository:
    path: Path

    @classmethod
    def all_in(cls, project_directory: Path) -> "list[Repository]":
        if _is_repository(project_directory):
            return [cls(project_directory)]
        return [cls(path) for path in sorted(project_directory.iterdir()) if _is_repository(path)]


def _is_repository(directory: Path) -> bool:
    return (directory / ".git").exists()
