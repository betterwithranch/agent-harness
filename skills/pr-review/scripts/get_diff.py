import argparse
import sys
from typing import BinaryIO

from checkout import Checkout
from comparison import Comparison
from errors import DiffError
from github import GitHubRepository


def pr_number(text: str) -> int:
    return int(text.removeprefix("#"))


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
        lines = comparison.report(checkout)
    except (DiffError, FileNotFoundError) as error:
        sys.stderr.write(f"error: {error}\n")
        return 1
    write_report(sys.stdout.buffer, lines)
    return 0


if __name__ == "__main__":
    sys.exit(main())
