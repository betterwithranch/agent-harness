import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path


def replace_json_file(path: Path, content: Mapping[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Replace the file whole: an interrupted write would leave JSON that no later hook can read.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary_file:
        temporary_path = Path(temporary_file.name)
    try:
        temporary_path.write_text(json.dumps(content), encoding="utf-8")
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)
