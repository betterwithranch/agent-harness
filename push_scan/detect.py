"""Name the private data in a file or message. Holds no private values itself."""

import re
from collections.abc import Mapping

# Claude Code sets the first three in cloud sessions. The last is the plugin's `private_values`.
VALUES = {
    "CLAUDE_CODE_USER_EMAIL": "account email",
    "CLAUDE_CODE_ACCOUNT_UUID": "account ID",
    "CLAUDE_CODE_ORGANIZATION_UUID": "organization ID",
    "CLAUDE_PLUGIN_OPTION_PRIVATE_VALUES": "value listed in private_values",
}
KEY = re.compile(
    rb"(?:(?<!\w)|(?<=\\[nrt]))(gh[pousr]_\w{36}|github_pat_\w{60}|sk-(ant|proj)-[\w-]{32}"
    rb"|AKIA[0-9A-Z]{16}|[sr]k_live_\w{24}|xox[abprs]-[\w-]{20})"
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----(\s|\\[rn])+[\w+/=]{40}"
)
TRANSCRIPT_LINE = re.compile(
    rb'^\{(?=.*"type": ?"(user|assistant|system|result)")(?=.*"(sessionId|session_id)":)',
    re.MULTILINE,
)
# A hand-written history that an eval replays has a transcript's format on purpose.
EVAL_HISTORY = re.compile(r"(^|/)evals/(.*/)?history\.jsonl$")


def kinds_in(path: str, content: bytes, environ: Mapping[str, str]) -> list[str]:
    """The kinds found in the path or the content, never the values."""
    searched = path.encode() + b"\n" + content
    text = searched.decode(errors="replace").lower()
    kinds = [
        kind
        for name, kind in VALUES.items()
        if any(v.strip() and v.strip().lower() in text for v in environ.get(name, "").split(","))
    ]
    if KEY.search(searched):
        kinds.append("API or private key")
    if TRANSCRIPT_LINE.search(searched) and not EVAL_HISTORY.search(path):
        kinds.append("session transcript")
    return kinds
