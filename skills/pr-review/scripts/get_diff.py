import argparse
import shlex
import sys

from checkout import Checkout
from comparison import Comparison
from errors import DiffError

NO_FILES = "(none: the head adds nothing to the base, as when the PR is already merged)"


def pr_number(text: str) -> int:
    return int(text.removeprefix("#"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("number", nargs="?", type=pr_number)
    number = parser.parse_args().number
    checkout = Checkout()
    try:
        comparison = Comparison.find(number, checkout)
        checkout.fetch(comparison.remote, comparison.refspecs)
        files = checkout.changed_files(comparison.revisions)
    except (DiffError, FileNotFoundError) as error:
        sys.stderr.write(f"error: {error}\n")
        return 1
    # The base branch's name comes from the repository, so quote it for the shell.
    diff = f"git diff {shlex.quote(comparison.revisions)}"
    lines = [comparison.summary, f"Diff: {diff}", "Files:", *(files or [NO_FILES])]
    # Windows' console encoding can't print every file name.
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
