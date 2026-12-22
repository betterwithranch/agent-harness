"""Claude Code hook: deny a push that would publish private data."""

import json
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from bash_push import runs_git
from detect import kinds_in
from pre_tool_use import denial_output
from unpushed import is_repository, unpushed

# What `cd`, `pushd` or `-C` names. Anything that isn't a repository is ignored.
NAMED_DIRECTORY = re.compile(r"""(\bcd|\bpushd|(?<=\s)-C)\s+("[^"]*"|'[^']*'|[^\s;&|)]+)""")
SHOWN = 20


def repositories(command: str, directory: Path) -> list[Path]:
    """The session's repository and any the command names."""
    current, named = directory, [directory]
    for move, name in NAMED_DIRECTORY.findall(command):
        target = current / Path(name.strip("\"'")).expanduser()
        named.append(target)
        # `git -C` leaves the shell where it was.
        if move != "-C" and target.is_dir():
            current = target
    return [d for d in named if d.is_dir() and is_repository(d)]


def findings(repository: Path, environ: Mapping[str, str]) -> list[str]:
    found = []
    for path, content in unpushed(repository):
        shown = "a file with a private name" if kinds_in(path, b"", environ) else path
        found += [f"- {kind} in {shown}" for kind in kinds_in(path, content, environ)]
    return found


def denial_reason(command: str, directory: Path, environ: Mapping[str, str]) -> str | None:
    if not runs_git(command, "push"):
        return None
    if runs_git(command, "commit"):
        return "Commit first, then run `git push` as its own command, so the commit can be scanned."
    scanned = repositories(command, directory)
    if not scanned:
        return "Can't tell which repository this pushes from. Run `git push` from inside it."
    found = list(dict.fromkeys(line for r in scanned for line in findings(r, environ)))
    if not found:
        return None
    return "\n".join(
        [
            "Push blocked: it would publish private data.",
            *found[:SHOWN],
            "Rewrite the commits to remove it: a later deletion still publishes it.",
            "Don't work around this check. If it is a false alarm, tell the user.",
        ]
    )


def main() -> None:
    payload = json.load(sys.stdin)
    command = payload["tool_input"]["command"]
    reason = denial_reason(command, Path(payload["cwd"]), os.environ)
    if reason:
        sys.stdout.write(json.dumps(denial_output(reason)))


if __name__ == "__main__":
    main()
