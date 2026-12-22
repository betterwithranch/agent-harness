"""Recognise private data in one file or message.

Knows nothing of git. Holds no private values: they are read from where the hook runs.
"""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

# Claude Code sets these in cloud sessions.
ENVIRONMENT_VALUES = {
    "CLAUDE_CODE_USER_EMAIL": "account email",
    "CLAUDE_CODE_ACCOUNT_UUID": "account ID",
    "CLAUDE_CODE_ORGANIZATION_UUID": "organization ID",
}
# The user's own comma-separated list.
EXTRA_VALUES = "HARNESS_PRIVATE_VALUES"

KEY_PATTERNS = {
    "GitHub token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{60,})",
    "Anthropic API key": rb"\bsk-ant-[\w-]{32,}",
    "OpenAI API key": rb"\bsk-(?:proj|svcacct)-[\w-]{32,}",
    "AWS access key": rb"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "Stripe live key": rb"\b[sr]k_live_[A-Za-z0-9]{24,}",
    "Slack token": rb"\bxox[abprs]-[A-Za-z0-9-]{20,}",
    # Line breaks may be escaped, as in a key held in JSON, and headers may come first.
    "private key": (
        rb"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:\s|\\[rn])+"
        rb"(?:[A-Za-z-]+: [^\n\\]*(?:\s|\\[rn])+)*[A-Za-z0-9+/=]{40,}"
    ),
}
TRANSCRIPT_TYPES = ("user", "assistant", "system", "result")


@dataclass(frozen=True)
class PrivateValue:
    kind: str
    value: str


def private_values(environ: Mapping[str, str]) -> list[PrivateValue]:
    values = [
        PrivateValue(kind, environ.get(name, "")) for name, kind in ENVIRONMENT_VALUES.items()
    ]
    values += [
        PrivateValue(f"value listed in {EXTRA_VALUES}", value.strip())
        for value in environ.get(EXTRA_VALUES, "").split(",")
    ]
    return [value for value in values if value.value]


def is_eval_history(path: str) -> bool:
    """A hand-written history that an eval replays has a transcript's format on purpose."""
    parts = PurePosixPath(path).parts
    return bool(parts) and parts[-1] == "history.jsonl" and "evals" in parts


def is_transcript(content: bytes) -> bool:
    for line in content.split(b"\n"):
        if not line.startswith(b"{"):
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if record.get("type") in TRANSCRIPT_TYPES and (
            "sessionId" in record or "session_id" in record
        ):
            return True
    return False


def kinds_in(path: str, content: bytes, values: list[PrivateValue]) -> list[str]:
    """Name what is private here, never the value itself."""
    searched = path.encode() + b"\n" + content
    folded = searched.decode(errors="replace").casefold()
    kinds = [v.kind for v in values if v.value.casefold() in folded]
    kinds += [kind for kind, pattern in KEY_PATTERNS.items() if re.search(pattern, searched)]
    if not is_eval_history(path) and is_transcript(content):
        kinds.append("session transcript")
    return list(dict.fromkeys(kinds))
