import json
import os
import sys
from pathlib import Path

import pytest

GH_THAT_RUNS_JQ = f"""#!{sys.executable}
import json, os, subprocess, sys
responses = json.loads(os.environ["GH_RESPONSES"])
endpoint, query = sys.argv[2], sys.argv[4]
if endpoint not in responses and "/pulls?head=" not in endpoint:
    sys.exit(f"no response for {{endpoint}}")
data = json.dumps(responses.get(endpoint, []))
sys.exit(subprocess.run(["jq", "-r", query], input=data, text=True).returncode)
"""


class FakeGitHub:
    def __init__(self, directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        gh = directory / "gh"
        directory.mkdir()
        gh.write_text(GH_THAT_RUNS_JQ)
        gh.chmod(0o755)
        monkeypatch.setenv("PATH", f"{directory}{os.pathsep}{os.environ['PATH']}")
        self._monkeypatch = monkeypatch
        self._responses: dict[str, object] = {}
        self._repository: dict[str, object] = {
            "full_name": "octo/app",
            "default_branch": "main",
            "html_url": "https://github.com/octo/app",
        }
        self._set("", self._repository)

    def is_fork_of(self, parent: str) -> None:
        self._set("", self._repository | {"parent": {"full_name": parent}})

    def has_pull(self, number: int, base: str) -> None:
        self._set(f"/pulls/{number}", self._pull(number, base, "octo:feature"))

    def has_open_pulls(self, head: str, *pulls: tuple[int, str]) -> None:
        data = [self._pull(number, base, head) for number, base in pulls]
        self._set(f"/pulls?head={head}&state=open", data)

    @staticmethod
    def _pull(number: int, base: str, head: str) -> dict[str, object]:
        return {"number": number, "base": {"ref": base}, "head": {"label": head}}

    def _set(self, path: str, data: object) -> None:
        self._responses["repos/{owner}/{repo}" + path] = data
        self._monkeypatch.setenv("GH_RESPONSES", json.dumps(self._responses))
