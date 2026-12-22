import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass

import review_gate_on_sys_path  # noqa: F401
from config import split_list
from published_item import PublishedItem

# Read from the environment git runs in, so that none of them is ever written to disk.
VARIABLES = {
    "CLAUDE_CODE_USER_EMAIL": "account email",
    "AGENT_HARNESS_PRIVATE_VALUES": "value you listed as private",
}


@dataclass(frozen=True)
class PrivateData:
    values: tuple[tuple[str, str], ...]

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> "PrivateData":
        return cls(
            tuple(
                (_comparable(value), kind)
                for variable, kind in VARIABLES.items()
                for value in split_list(environ.get(variable, ""))
            )
        )

    def kinds_in(self, item: PublishedItem) -> list[str]:
        texts = [_comparable(reading.decode(errors="replace")) for reading in item.readings]
        kinds = [kind for value, kind in self.values if any(value in text for text in texts)]
        return list(dict.fromkeys(kinds))


def _comparable(text: str) -> str:
    # An accented letter can be stored as one character or as a letter and a separate accent.
    return unicodedata.normalize("NFC", text).lower()
