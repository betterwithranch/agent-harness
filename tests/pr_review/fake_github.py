import json
import os
import sys
from pathlib import Path

import pytest

SCRIPT = f"""#!{sys.executable}
import json, os, subprocess, sys
responses = json.loads(os.environ["GH_RESPONSES"])
if sys.argv[2] not in responses:
    sys.exit(f"no response for {{sys.argv[2]}}")
response = json.dumps(responses[sys.argv[2]])
subprocess.run(["jq", "-r", sys.argv[4]], input=response, text=True, check=True)
"""


class FakeGitHub:
    def __init__(self, directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        gh = directory / "gh"
        directory.mkdir()
        gh.write_text(SCRIPT)
        gh.chmod(0o755)
        monkeypatch.setenv("PATH", f"{directory}{os.pathsep}{os.environ['PATH']}")
        self._monkeypatch = monkeypatch
        self._responses: dict[str, object] = {}
        self._set("", {"full_name": "octo/app", "default_branch": "main"})

    def has_pull(self, number: int, base: str) -> None:
        self._set(f"/pulls/{number}", {"base": {"ref": base}})

    def has_open_pull(self, head: str, base: str | None) -> None:
        pulls = [{"base": {"ref": base}}] if base else []
        self._set(f"/pulls?head={head}&state=open", pulls)

    def _set(self, path: str, response: object) -> None:
        self._responses["repos/{owner}/{repo}" + path] = response
        self._monkeypatch.setenv("GH_RESPONSES", json.dumps(self._responses))
