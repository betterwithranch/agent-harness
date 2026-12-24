import argparse
import sys

from checkout import Checkout
from comparison import Comparison
from diff_error import DiffError
from github_repository import GitHubRepository


def parse_pr_number(text: str) -> int:
    return int(text.removeprefix("#"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("number", nargs="?", type=parse_pr_number)
    number = parser.parse_args().number
    checkout = Checkout()
    try:
        comparison = Comparison.find(number, checkout, GitHubRepository.current())
        checkout.fetch(comparison.remote, comparison.refspecs)
        lines = comparison.report(checkout)
    except (DiffError, FileNotFoundError) as error:
        sys.stderr.write(f"error: {error}\n")
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
