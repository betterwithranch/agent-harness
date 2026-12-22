"""Fetch what a review compares and print the diff command and changed files.

Usage: get_diff.py [pr-number]. Without a number, the head is HEAD and the base is the
open PR's, or the default branch when there is none. The working tree is not changed.
"""

import sys

import comparison
import report
import repository
from commands import CommandError

USAGE = "usage: get_diff.py [pr-number]"


def parse_number(argv: list[str]) -> int | None:
    if not argv:
        return None
    number = argv[0].removeprefix("#")
    if len(argv) > 1 or not number.isdigit():
        raise ValueError(USAGE)
    return int(number)


def main(argv: list[str]) -> int:
    try:
        number = parse_number(argv)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    warnings: list[str] = []
    try:
        target = comparison.find_target(number, warnings)
        comparison.fetch(target, warnings)
        files = repository.changed_files(target.revisions)
    except CommandError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(report.render(target, files, warnings))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
