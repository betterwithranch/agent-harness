from collections.abc import Mapping
from dataclasses import dataclass

import review_gate_on_sys_path  # noqa: F401
from plugin_options import split_list
from published_item import PublishedItem

# Read from the environment git runs in, so that none of them is ever written to disk.
VARIABLES = {
    "CLAUDE_CODE_USER_EMAIL": "account email",
    "AGENT_HARNESS_PRIVATE_VALUES": "value listed in AGENT_HARNESS_PRIVATE_VALUES",
}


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
        texts = [reading.decode(errors="replace").lower() for reading in item.readings]
        kinds = [kind for value, kind in self.values if any(value in text for text in texts)]
        return list(dict.fromkeys(kinds))
