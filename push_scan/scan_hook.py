"""Claude Code hook: deny a push that would publish private data."""

import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path

# Claude Code sets the first three in cloud sessions. The last is the user's own list.
VALUES = {
    "CLAUDE_CODE_USER_EMAIL": "account email",
    "CLAUDE_CODE_ACCOUNT_UUID": "account ID",
    "CLAUDE_CODE_ORGANIZATION_UUID": "organization ID",
    "HARNESS_PRIVATE_VALUES": "value listed in HARNESS_PRIVATE_VALUES",
}
KEY = re.compile(
    rb"(?:(?<!\w)|(?<=\\[nrt]))(gh[pousr]_\w{36}|github_pat_\w{60}|sk-(ant|proj)-[\w-]{32}"
    rb"|AKIA[0-9A-Z]{16}"
    rb"|[sr]k_live_\w{24}|xox[abprs]-[\w-]{20})"
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----(\s|\\[rn])+[\w+/=]{40}"
)
TRANSCRIPT_LINE = re.compile(
    rb'^\{(?=.*"type": ?"(user|assistant|system|result)")(?=.*"(sessionId|session_id)":)',
    re.MULTILINE,
)
# A hand-written history that an eval replays has a transcript's format on purpose.
EVAL_HISTORY = re.compile(r"(^|/)evals/(.*/)?history\.jsonl$")
PATH = r"""("[^"]*"|'[^']*'|[^\s;&|)]+)"""
CHANGES_DIRECTORY = re.compile(r"(?:^|[;&|(\n])\s*(?:cd|pushd)\s+" + PATH)
CONFIG = r"""\s+-c\s+(?:[^\s"';&|]|"[^"]*"|'[^']*')+"""
GIT_DIRECTORY = re.compile(r"\bgit(?:" + CONFIG + r"|\s+--\S+)*\s+-C\s+" + PATH)
RUNS_GIT = r"\bgit\b[^;&|\n]*\s(?:%s)(?![\w./-])"
COMMITS = re.compile(RUNS_GIT % "commit")
# Commands that write a message the hook can only see in their own text.
WRITES_MESSAGE = re.compile(RUNS_GIT % "commit|tag|merge|notes")
# An author's address is part of every commit, so naming it in a command publishes nothing new.
AUTHOR = re.compile(r"""(--author[= ]|user\.email[= ])("[^"]*"|'[^']*'|\S+)""")


def git(directory: Path, *arguments: str, stdin: bytes | None = None) -> bytes:
    command = ["git", "-C", str(directory), *arguments]
    return subprocess.run(command, input=stdin, capture_output=True, check=True).stdout


def unpushed(directory: Path) -> Iterator[tuple[str, bytes]]:
    """Each file and message in local commits that no remote has."""
    revisions = ("--exclude=refs/stash", "--all", "--not", "--remotes")
    listing = git(directory, "rev-list", "--objects", *revisions).decode(errors="replace")
    paths = dict(line.partition(" ")[::2] for line in listing.split("\n") if line)
    requests = "".join(f"{sha}\n" for sha in paths).encode()
    batch = git(directory, "cat-file", "--batch", stdin=requests)
    offset = 0
    while offset < len(batch):
        start = batch.index(b"\n", offset) + 1
        sha, kind, size = batch[offset:start].decode().split()
        content = batch[start : start + int(size)]
        offset = start + int(size) + 1
        if kind == "blob":
            yield paths[sha], content
        elif kind != "tree":
            # The message only: every commit carries its author's address.
            yield f"the message of {kind} {sha[:7]}", content.partition(b"\n\n")[2]


def uncommitted(directory: Path) -> Iterator[tuple[str, bytes]]:
    """What a commit made by the same command could take: staged, changed and new files."""
    root = Path(git(directory, "rev-parse", "--show-toplevel").decode().strip())
    staged = ("diff", "--cached", "--name-only", "--diff-filter=du", "--ignore-submodules")
    for path in filter(None, git(root, *staged, "-z").decode().split("\0")):
        yield path, git(root, "cat-file", "blob", f":{path}")
    changed = ("ls-files", "--modified", "--others", "--exclude-standard", "-z")
    for path in filter(None, git(root, *changed).decode().split("\0")):
        if (root / path).is_file():
            yield path, (root / path).read_bytes()


def kinds_in(path: str, content: bytes, environ: Mapping[str, str]) -> list[str]:
    content = path.encode() + b"\n" + content
    text = content.decode(errors="replace").lower()
    kinds = [
        kind
        for name, kind in VALUES.items()
        if any(v.strip() and v.strip().lower() in text for v in environ.get(name, "").split(","))
    ]
    if KEY.search(content):
        kinds.append("API or private key")
    if TRANSCRIPT_LINE.search(content) and not EVAL_HISTORY.search(path):
        kinds.append("session transcript")
    return kinds


def repositories(command: str, directory: Path) -> list[Path] | None:
    """The session's directory and each one the command moves to. None if one can't be found."""
    current, visited = directory, [directory]
    for match in CHANGES_DIRECTORY.finditer(command):
        current = current / Path(match[1].strip("\"'")).expanduser()
        visited.append(current)
    # `git -C` leaves the shell where it was.
    for match in GIT_DIRECTORY.finditer(command):
        visited.append(current / Path(match[1].strip("\"'")).expanduser())
    if not all(d.is_dir() for d in visited):
        return None
    inside = ["git", "rev-parse", "--is-inside-work-tree"]
    return [
        d
        for d in visited
        if subprocess.run(inside, cwd=d, capture_output=True, check=False).returncode == 0
    ]


def denial_reason(command: str, directory: Path, environ: Mapping[str, str]) -> str | None:
    found = []
    directories = repositories(command, directory)
    if not directories:
        return "Can't tell which repository this pushes from. Run `git push` from inside it."
    for repository in directories:
        items = list(unpushed(repository))
        # A new commit or tag doesn't exist yet: scan what could go into it.
        if COMMITS.search(command):
            items += uncommitted(repository)
        if WRITES_MESSAGE.search(command):
            items.append(("the command itself", AUTHOR.sub("", command).encode()))
        for path, content in items:
            shown = "a file with a private name" if kinds_in(path, b"", environ) else path
            found += [f"- {kind} in {shown}" for kind in kinds_in(path, content, environ)]
    if not found:
        return None
    return "\n".join(
        ["Push blocked: it would publish private data.", *list(dict.fromkeys(found))[:20]]
        + ["Rewrite the commits to remove it: a later deletion still publishes it."]
        + ["Don't work around this check. If it is a false alarm, tell the user."]
    )


def main() -> None:
    payload = json.load(sys.stdin)
    command = payload["tool_input"]["command"]
    reason = denial_reason(command, Path(payload["cwd"]), os.environ)
    if reason:
        output = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
        sys.stdout.write(json.dumps({"hookSpecificOutput": output}))


if __name__ == "__main__":
    main()
