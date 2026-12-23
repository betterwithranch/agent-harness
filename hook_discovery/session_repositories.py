from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SessionRepositories:
    paths: tuple[Path, ...] = ()

    @classmethod
    def from_start_directory(cls, start_directory: Path) -> "SessionRepositories":
        if _is_repository(start_directory):
            return cls((start_directory,))
        return cls(
            tuple(path for path in sorted(start_directory.iterdir()) if _is_repository(path))
        )


def _is_repository(directory: Path) -> bool:
    return (directory / ".git").exists()
