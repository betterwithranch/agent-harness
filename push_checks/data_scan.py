from dataclasses import dataclass

from betterleaks import items_holding_secrets
from private_data import PrivateData
from published_item import PublishedItem
from refusal import Refusal

MAX_LISTED_FINDINGS = 20


@dataclass(frozen=True)
class DataScan:
    private_data: PrivateData

    def redacted_findings(self, items: list[PublishedItem]) -> list[str]:
        found = self._search(items)
        # A label holds a file's name, which can itself be what must not be repeated.
        labels = [PublishedItem(item.label, item.label.encode()) for item, _ in found]
        unsafe = {item.label for item, _ in self._search(labels)}
        lines = (
            f"- {kind} in {'a file with a private name' if item.label in unsafe else item.label}"
            for item, kind in found
        )
        return list(dict.fromkeys(lines))

    def _search(self, items: list[PublishedItem]) -> list[tuple[PublishedItem, str]]:
        found = [
            (item, kind) for item in items for kind in self.private_data.kinds_in(item.readings)
        ]
        secrets = items_holding_secrets(items)
        secrets += [(item, "private-key") for item in items if item.holds_private_key]
        found += [(item, f"API or private key ({rule})") for item, rule in secrets]
        return found


def block_message(found: list[str]) -> str:
    unlisted = len(found) - MAX_LISTED_FINDINGS
    return "\n".join(
        [
            Refusal("it would publish private data.").message,
            *found[:MAX_LISTED_FINDINGS],
            *([f"- and {unlisted} more"] if unlisted > 0 else []),
            "Rewrite the commits to remove it: a later deletion still publishes it.",
            "Don't work around this check. If it is a false alarm, tell the user.",
        ]
    )
