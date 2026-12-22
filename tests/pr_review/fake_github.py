import json
import os
import sys
from pathlib import Path

import pytest

SCRIPT = f"""#!{sys.executable}
import json, os, sys
responses = json.loads(os.environ["GH_RESPONSES"])
endpoint = sys.argv[2]
if endpoint in responses:
    print(responses[endpoint])
elif "/pulls?head=" not in endpoint:
    sys.exit(f"no response for {{endpoint}}")
"""


class FakeGitHub:
    """Each response is what `gh` prints after its `--jq` filter."""

    def __init__(self, directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        gh = directory / "gh"
        directory.mkdir()
        gh.write_text(SCRIPT)
        gh.chmod(0o755)
        monkeypatch.setenv("PATH", f"{directory}{os.pathsep}{os.environ['PATH']}")
        self._monkeypatch = monkeypatch
        self._responses: dict[str, str] = {}
        self._set("", "octo/app main")

    def has_pull(self, number: int, base: str) -> None:
        self._set(f"/pulls/{number}", f"{number} {base}")

    def has_open_pulls(self, head: str, *pulls: tuple[int, str]) -> None:
        lines = "\n".join(f"{number} {base}" for number, base in pulls)
        self._set(f"/pulls?head={head}&state=open", lines)

    def _set(self, path: str, response: str) -> None:
        self._responses["repos/{owner}/{repo}" + path] = response
        self._monkeypatch.setenv("GH_RESPONSES", json.dumps(self._responses))
