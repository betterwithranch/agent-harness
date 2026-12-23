from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SessionRepositories:
    paths: tuple[Path, ...] = ()

    @classmethod
    def from_start_directory(cls, start: Path) -> "SessionRepositories":
        if _is_checkout(start):
            return cls((start,))
        return cls(tuple(path for path in sorted(start.iterdir()) if _is_checkout(path)))


def _is_checkout(directory: Path) -> bool:
    return (directory / ".git").exists()
