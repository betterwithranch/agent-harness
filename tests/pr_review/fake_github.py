import json
import os
import sys
from pathlib import Path

import pytest

SCRIPT = f"""#!{sys.executable}
import json, os, sys
jq_outputs = json.loads(os.environ["GH_JQ_OUTPUTS"])
endpoint = sys.argv[2]
if endpoint in jq_outputs:
    print(jq_outputs[endpoint])
elif "/pulls?head=" not in endpoint:
    sys.exit(f"no response for {{endpoint}}")
"""


class FakeGitHub:
    def __init__(self, directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        gh = directory / "gh"
        directory.mkdir()
        gh.write_text(SCRIPT)
        gh.chmod(0o755)
        monkeypatch.setenv("PATH", f"{directory}{os.pathsep}{os.environ['PATH']}")
        self._monkeypatch = monkeypatch
        self._jq_outputs: dict[str, str] = {}
        self._set("", "octo/app main")

    def has_pull(self, number: int, base: str) -> None:
        self._set(f"/pulls/{number}", f"{number} {base} octo:feature")

    def has_open_pulls(self, head: str, *pulls: tuple[int, str]) -> None:
        lines = "\n".join(f"{number} {base} {head}" for number, base in pulls)
        self._set(f"/pulls?head={head}&state=open", lines)

    def _set(self, path: str, jq_output: str) -> None:
        self._jq_outputs["repos/{owner}/{repo}" + path] = jq_output
        self._monkeypatch.setenv("GH_JQ_OUTPUTS", json.dumps(self._jq_outputs))
