import json
import os
import re
import subprocess
from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import accumulate

from command_failure import CommandFailure
from published_item import PublishedItem

SCANNER = "betterleaks"
NOT_ON_PATH = f"`{SCANNER}` is not on PATH"
# These name other rules or allow lists, which would replace the ones the check relies on.
SETTING_PREFIXES = ("BETTERLEAKS_", "GITLEAKS_")
# The scanner reads stdin in blocks, and misses a key that one of its cuts goes through. It cuts
# at a blank line when one is near, so content is passed in short pieces with blank lines between.
SEPARATOR = b"\n\n"
PIECE_SIZE = 10_000
# Longer than any key, so that each one lies whole in some piece.
PIECE_OVERLAP = 5_000
UUID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


class ScannerError(Exception):
    pass


class MissingScanner(ScannerError):
    pass


@dataclass(frozen=True)
class _Finding:
    first_line: int
    last_line: int
    rule: str
    value: str

    @classmethod
    def from_report(cls, report: bytes) -> list["_Finding"]:
        return [
            cls(
                finding["location"]["start_line"],
                finding["location"]["end_line"],
                finding["rule_id"],
                finding["match"]["value"],
            )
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
            for piece in _pieces(reading):
                holders.setdefault(piece, []).append(item)
    if not holders:
        return []
    found = (
        (item, finding.rule)
        for piece, finding in _findings_in(list(holders))
        if not finding.is_identifier
        for item in holders[piece]
    )
    return list(dict.fromkeys(found))


def _pieces(content: bytes) -> list[bytes]:
    step = PIECE_SIZE - PIECE_OVERLAP
    starts = range(0, max(len(content) - PIECE_OVERLAP, 1), step)
    return [content[start : start + PIECE_SIZE] for start in starts]


def _findings_in(pieces: list[bytes]) -> Iterator[tuple[bytes, _Finding]]:
    lines = (piece.count(b"\n") + SEPARATOR.count(b"\n") for piece in pieces)
    first_lines = list(accumulate(lines, initial=1))
    for finding in _Finding.from_report(_scan(SEPARATOR.join(pieces))):
        first = bisect_right(first_lines, finding.first_line) - 1
        last = bisect_right(first_lines, finding.last_line) - 1
        if first == last:
            yield pieces[first], finding
        else:
            # The match ran across pieces, so each is scanned alone to see what it holds.
            for piece in pieces[first : last + 1]:
                yield from _findings_in([piece])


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
