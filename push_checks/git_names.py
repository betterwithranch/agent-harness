# Names git holds need not be UTF-8.


def read_name(raw: bytes) -> str:
    """Keeps what isn't UTF-8, so that `name_bytes` gives git back the same bytes."""
    return raw.decode(errors="surrogateescape")


def name_bytes(name: str) -> bytes:
    return name.encode(errors="surrogateescape")


def shown_name(raw: bytes) -> str:
    return raw.decode(errors="replace")
