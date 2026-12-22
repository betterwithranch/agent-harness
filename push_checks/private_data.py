import re
from collections.abc import Mapping
from dataclasses import dataclass

import review_gate_on_sys_path  # noqa: F401
from plugin_options import split_list
from published_item import PublishedItem

VARIABLES = {
    "CLAUDE_CODE_USER_EMAIL": "account email",
    "CLAUDE_CODE_ACCOUNT_UUID": "account ID",
    "CLAUDE_CODE_ORGANIZATION_UUID": "organization ID",
    "CLAUDE_PLUGIN_OPTION_PRIVATE_VALUES": "value listed in private_values",
}
# A real transcript's session ID is a UUID; a hand-written fixture's usually isn't.
TRANSCRIPT_LINE = re.compile(
    rb'^\{(?=.*"type": ?"(user|assistant|system|result)")'
    rb'(?=.*"(sessionId|session_id)": ?"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")',
    re.MULTILINE,
)
# A hand-written history that an eval replays has a transcript's format on purpose.
EVAL_HISTORY = re.compile(r"(^|/)evals/(.*/)?history\.jsonl$")


@dataclass(frozen=True)
class PrivateData:
    values: tuple[tuple[str, str], ...]

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> "PrivateData":
        return cls(
            tuple(
                (value.lower(), kind)
                for variable, kind in VARIABLES.items()
                for value in split_list(environ.get(variable, ""))
            )
        )

    def kinds_in(self, item: PublishedItem) -> list[str]:
        readings = item.readings
        texts = [reading.decode(errors="replace").lower() for reading in readings]
        kinds = [kind for value, kind in self.values if any(value in text for text in texts)]
        is_transcript = any(TRANSCRIPT_LINE.search(reading) for reading in readings)
        if is_transcript and not EVAL_HISTORY.search(item.path):
            kinds.append("session transcript")
        return list(dict.fromkeys(kinds))
