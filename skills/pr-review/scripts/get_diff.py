import argparse
import shlex
import sys
from typing import BinaryIO

from checkout import Checkout
from comparison import Comparison
from errors import DiffError
from github import GitHubRepository

NO_FILES = "(none: the head adds nothing to the base)"


def pr_number(text: str) -> int:
    return int(text.removeprefix("#"))


def report_lines(summary: str, notes: list[str], revisions: str, files: list[str]) -> list[str]:
    # The base branch's name comes from the repository, so quote it for the shell.
    diff = f"Diff: git diff {shlex.quote(revisions)}"
    return [summary, *notes, diff, "Files:", *(files or [NO_FILES])]


def write_report(stream: BinaryIO, lines: list[str]) -> None:
    # Windows' console encoding can't print every file name.
    stream.write(("\n".join(lines) + "\n").encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("number", nargs="?", type=pr_number)
    number = parser.parse_args().number
    checkout = Checkout()
    try:
        comparison = Comparison.find(number, checkout, GitHubRepository.current())
        checkout.fetch(comparison.remote, comparison.refspecs)
        files = checkout.changed_files(comparison.revisions)
        notes = comparison.unreviewed(checkout)
    except (DiffError, FileNotFoundError) as error:
        sys.stderr.write(f"error: {error}\n")
        return 1
    lines = report_lines(comparison.summary, notes, comparison.revisions, files)
    write_report(sys.stdout.buffer, lines)
    return 0


if __name__ == "__main__":
    sys.exit(main())
