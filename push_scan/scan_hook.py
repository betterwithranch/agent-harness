"""Claude Code hook: deny a push that would publish private data."""

import json
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from bash_push import runs_git
from detect import private_data_kinds
from pre_tool_use import denial_output
from unpushed import is_repository, unpushed_files_and_messages

DIRECTORY_ARGUMENT = re.compile(
    r"""(?:(?P<moves_shell>\bcd|\bpushd)|(?<=\s)-C)\s+(?P<path>"[^"]*"|'[^']*'|[^\s;&|)]+)"""
)
MAX_LISTED_FINDINGS = 20


def repositories_pushed_from(command: str, directory: Path) -> list[Path]:
    current, named = directory, [directory]
    for argument in DIRECTORY_ARGUMENT.finditer(command):
        target = current / Path(argument["path"].strip("\"'")).expanduser()
        named.append(target)
        if argument["moves_shell"] and target.is_dir():
            current = target
    return [d for d in named if d.is_dir() and is_repository(d)]


def findings(repository: Path, environ: Mapping[str, str]) -> list[str]:
    found = []
    for path, content in unpushed_files_and_messages(repository):
        name_is_private = private_data_kinds(path, b"", environ)
        label = "a file with a private name" if name_is_private else path
        found += [f"- {kind} in {label}" for kind in private_data_kinds(path, content, environ)]
    return found


def denial_reason(command: str, directory: Path, environ: Mapping[str, str]) -> str | None:
    if not runs_git(command, "push"):
        return None
    if runs_git(command, "commit"):
        return "Commit first, then run `git push` as its own command, so the commit can be scanned."
    scanned = repositories_pushed_from(command, directory)
    if not scanned:
        return "Can't tell which repository this pushes from. Run `git push` from inside it."
    found = list(dict.fromkeys(line for r in scanned for line in findings(r, environ)))
    if not found:
        return None
    return "\n".join(
        [
            "Push blocked: it would publish private data.",
            *found[:MAX_LISTED_FINDINGS],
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
