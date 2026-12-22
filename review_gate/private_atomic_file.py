import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PrivateAtomicFile:
    path: Path

    def write(self, text: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as file:
            temporary = Path(file.name)
        try:
            temporary.write_text(text)
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)
