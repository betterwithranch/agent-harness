import json
import os
import re
import subprocess
from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate

from command_failure import CommandFailure
from published_item import PublishedItem

SCANNER = "betterleaks"
NOT_ON_PATH = f"`{SCANNER}` is not on PATH"
# These name other rules or allow lists, which would replace the ones the check relies on.
SETTING_PREFIXES = ("BETTERLEAKS_", "GITLEAKS_")
# Keeps a match from running on from one content into the next.
SEPARATOR = b"\n\n"
UUID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


class ScannerError(Exception):
    pass


class MissingScanner(ScannerError):
    pass


@dataclass(frozen=True)
class _Finding:
    line: int
    rule: str
    value: str

    @classmethod
    def from_report(cls, report: bytes) -> list["_Finding"]:
        return [
            cls(finding["location"]["start_line"], finding["rule_id"], finding["match"]["value"])
            for finding in json.loads(report.decode(errors="replace"))["findings"]
        ]

    @property
    def is_identifier(self) -> bool:
        # A UUID names something. It isn't private, whatever it is assigned to.
        return bool(UUID.fullmatch(self.value))


def items_holding_secrets(items: list[PublishedItem]) -> list[tuple[PublishedItem, str]]:
    holders: dict[bytes, list[PublishedItem]] = {}
    for item in items:
        for reading in item.readings:
            holders.setdefault(reading, []).append(item)
    if not holders:
        return []
    contents = list(holders)
    lines = (content.count(b"\n") + SEPARATOR.count(b"\n") for content in contents)
    first_lines = list(accumulate(lines, initial=1))
    return [
        (item, finding.rule)
        for finding in _Finding.from_report(_scan(SEPARATOR.join(contents)))
        if not finding.is_identifier
        for item in holders[contents[bisect_right(first_lines, finding.line) - 1]]
    ]


def _scan(text: bytes) -> bytes:
    command = [SCANNER, "stdin", "--output", "-", "--silent", "--exit-code=0"]
    # Allow markers would let the content being pushed switch the check off.
    command += ["--no-allow-signatures"]
    environ = {
        name: value for name, value in os.environ.items() if not name.startswith(SETTING_PREFIXES)
    }
    try:
        result = subprocess.run(command, input=text, check=True, capture_output=True, env=environ)
    except FileNotFoundError as error:
        raise MissingScanner(NOT_ON_PATH) from error
    except subprocess.CalledProcessError as error:
        raise ScannerError(CommandFailure(SCANNER, error.returncode).message) from error
    return result.stdout
