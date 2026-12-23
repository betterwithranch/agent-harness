from collections.abc import Iterable


def _is_ref_deletion(local_sha: str) -> bool:
    return not local_sha.strip("0")


def parse_pushed_shas(ref_lines: Iterable[str]) -> list[str]:
    local_shas = (line.split()[1] for line in ref_lines)
    return [sha for sha in local_shas if not _is_ref_deletion(sha)]
