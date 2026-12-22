import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from command_failure import CommandFailure
from published_item import PublishedItem

SCANNER = "betterleaks"
NOT_ON_PATH = f"`{SCANNER}` is not on PATH"
# These name other rules or allow lists, which would replace the ones the check relies on.
SETTING_PREFIXES = ("BETTERLEAKS_", "GITLEAKS_")


class ScannerError(Exception):
    pass


class MissingScanner(ScannerError):
    pass


@dataclass(frozen=True)
class _Finding:
    file: str
    rule: str

    @classmethod
    def from_report(cls, report: str, scanned: Path) -> list["_Finding"]:
        return [
            cls(
                # A file inside an archive is reported as `archive!member`.
                Path(finding["location"]["path"]).relative_to(scanned).parts[0].split("!")[0],
                finding["rule_id"],
            )
            for finding in json.loads(report)["findings"]
        ]


def items_holding_secrets(items: list[PublishedItem]) -> list[tuple[PublishedItem, str]]:
    holders: dict[bytes, list[PublishedItem]] = {}
    for item in items:
        for reading in item.readings:
            holders.setdefault(reading, []).append(item)
    if not holders:
        return []
    with tempfile.TemporaryDirectory() as directory:
        scanned = Path(directory, "scanned")
        scanned.mkdir()
        # Numbered, not named: the scanner skips files by name, such as lock files and images.
        for number, content in enumerate(holders):
            (scanned / str(number)).write_bytes(content)
        report = Path(directory, "report.json")
        _scan(scanned, report)
        found = _Finding.from_report(report.read_text(), scanned)
    by_number = list(holders.values())
    return [(item, finding.rule) for finding in found for item in by_number[int(finding.file)]]


def _scan(scanned: Path, report: Path) -> None:
    command = [SCANNER, "filesystem", str(scanned), "--output", str(report), "--silent"]
    # Allow markers would let the content being pushed switch the check off.
    command += ["--redact", "--no-allow-signatures", "--exit-code=0"]
    environ = {
        name: value for name, value in os.environ.items() if not name.startswith(SETTING_PREFIXES)
    }
    try:
        subprocess.run(command, check=True, capture_output=True, env=environ)
    except FileNotFoundError as error:
        raise MissingScanner(NOT_ON_PATH) from error
    except subprocess.CalledProcessError as error:
        raise ScannerError(CommandFailure(SCANNER, error.returncode).message) from error
