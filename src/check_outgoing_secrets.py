import sys
from collections.abc import Iterable

from secret_scanning import scan_outgoing_commits


def _is_ref_deletion(local_sha: str) -> bool:
    return not local_sha.strip("0")


def _parse_pushed_shas(ref_lines: Iterable[str]) -> list[str]:
    local_shas = (line.split()[1] for line in ref_lines)
    return [sha for sha in local_shas if not _is_ref_deletion(sha)]


def main() -> None:
    remote_name = sys.argv[1]
    sys.exit(scan_outgoing_commits(remote_name, _parse_pushed_shas(sys.stdin)))


if __name__ == "__main__":
    main()
